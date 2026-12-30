"""The sandbox every agent tool runs in.

Every file operation and command an agent makes runs in a child process
confined by nono (Landlock on Linux, Seatbelt on macOS). The harness, which
holds the agent loop and the API keys, stays outside.

`make_sandbox` is the one place that picks the backend: everything else talks
to the Deep Agents `SandboxBackendProtocol`, so another backend (OpenSandbox, say)
can replace nono here alone, with the escape tests as the gate.
"""

from __future__ import annotations

import contextlib
import os
import shutil
import signal
import subprocess
from collections.abc import Sequence
from pathlib import Path

from deepagents.backends.protocol import ExecuteResponse
from langchain_nono import Change, NonoSandbox
from nono_py.limited import caps_to_flags, find_nono_binary

# prlimit caps each command's address space. Python needs a few hundred MiB of
# it to start, so the floor here keeps the file tools (which run python3) usable.
DEFAULT_MEMORY_BYTES = 1024**3  # 1 GiB
DEFAULT_TIMEOUT_SECONDS = 10 * 60
PRLIMIT = "/usr/bin/prlimit"
# Turns on nono's pathname AF_UNIX mediation: no Unix socket is granted, so
# connect() to one (the session D-Bus, say) is refused.
PROFILE = Path(__file__).parent / "nono-profile.json"
TIMEOUT_EXIT = 124


class Sandbox(NonoSandbox):
    """NonoSandbox whose commands run under the nono CLI, with a memory cap.

    langchain-nono runs commands through nono-py in its default enforcement
    mode, which leaves two holes Landlock (ABI 8 here) doesn't close: UDP,
    which reached DNS on the internet, and connect() to named AF_UNIX
    sockets, through which the session D-Bus and `systemd-run --user` ran a
    command outside the sandbox. nono-py 0.16 can't close the second, so each
    command goes through `nono run` instead: --block-net brings nono's
    seccomp baseline (no UDP, raw or other non-IP sockets, no io_uring) and
    the profile's af_unix_mediation refuses every Unix socket. The grants are
    the ones langchain-nono built, translated by nono_py.limited.

    langchain-nono enforces only a timeout, so the
    command also runs under prlimit, which sets the soft and hard memory
    limit together: the command can't raise it again.

    File transfer and snapshots stay langchain-nono's; they run in the
    harness, outside the sandbox.
    """

    def __init__(self, *, memory_bytes: int = DEFAULT_MEMORY_BYTES, **kwargs) -> None:
        if memory_bytes <= 0:
            raise ValueError(f"memory_bytes must be positive, got {memory_bytes}")
        if not os.access(PRLIMIT, os.X_OK):
            raise RuntimeError(f"{PRLIMIT} not found: the sandbox can't cap memory without it")
        super().__init__(**kwargs)
        self.memory_bytes = memory_bytes
        self.workspace = Path(self._working_dir)
        self._nono = [find_nono_binary(), "run", "--silent", "--no-diagnostics", "--profile", str(PROFILE)]
        self._grants = caps_to_flags(self._caps)
        if "--block-net" not in self._grants:
            raise ValueError("the sandbox must block the network")

    def execute(self, command: str, *, timeout: int | None = None) -> ExecuteResponse:
        timeout = timeout if timeout is not None else self._default_timeout
        if timeout <= 0:
            raise ValueError(f"timeout must be positive, got {timeout}")
        argv = [*self._nono, *self._grants, "--", PRLIMIT, f"--as={self.memory_bytes}", "--", "/bin/bash", "-c", command]
        # Its own session, so a timeout kills nono and the whole sandboxed tree.
        proc = subprocess.Popen(
            argv,
            cwd=self._working_dir,
            env=dict(self._sandbox_env()),
            stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            start_new_session=True,
        )
        try:
            stdout, stderr = proc.communicate(timeout=timeout)
            code = proc.returncode
        except subprocess.TimeoutExpired:
            with contextlib.suppress(ProcessLookupError):
                os.killpg(proc.pid, signal.SIGKILL)
            stdout, stderr = proc.communicate()
            code = TIMEOUT_EXIT
        output = stdout.decode("utf-8", errors="replace")
        if err := stderr.decode("utf-8", errors="replace").strip():
            output += f"\n<stderr>{err}</stderr>"
        truncated = len(output.encode("utf-8")) > self._max_output_bytes
        if truncated:
            output = output.encode("utf-8")[: self._max_output_bytes].decode("utf-8", errors="ignore")
        return ExecuteResponse(output=output, exit_code=code, truncated=truncated)

    # Snapshots. The harness takes one before each
    # writing attempt; the diff is the record of what the agent changed, and a
    # failed attempt is rolled back from it.

    def snapshot(self) -> int:
        """Snapshot the workspace and return the snapshot's number."""
        if self.snapshot_count() == 0:
            manifest = self.create_snapshot_baseline()
        else:
            manifest, _changes = self.create_snapshot_incremental()
        return manifest.number

    def changes_since(self, number: int) -> list[Change]:
        """What changed in the workspace since snapshot `number`.

        Each entry is what a rollback to `number` would undo.
        """
        return list(self.compute_restore_diff(number))

    def rollback(self, number: int) -> list[Change]:
        """Put the workspace back as it was at snapshot `number`."""
        return list(self.restore_snapshot(number))


def make_sandbox(
    workspace: str | os.PathLike[str],
    *,
    read_only: Sequence[str | os.PathLike[str]] = (),
    session_dir: str | os.PathLike[str] | None = None,
    memory_bytes: int = DEFAULT_MEMORY_BYTES,
    timeout: int = DEFAULT_TIMEOUT_SECONDS,
) -> Sandbox:
    """The sandbox for one agent.

    workspace is the only writable path, and the agent's file tools treat it
    as `/`. read_only paths (skills, anchor readings, other inputs) can be read
    at their host paths but not written. Network is blocked with no proxy.
    session_dir holds snapshots; keep it outside every path the sandbox can
    reach, so the agent can't touch its own record.
    """
    workspace = Path(workspace).resolve()
    reachable = [workspace, *(Path(p).resolve() for p in read_only)]
    if session_dir is not None:
        session = Path(session_dir).resolve()
        if any(session.is_relative_to(p) or p.is_relative_to(session) for p in reachable):
            raise ValueError(f"session_dir {session} overlaps a path the sandbox can reach")
        session.mkdir(parents=True, exist_ok=True)
    return Sandbox(
        working_dir=str(workspace),
        allow_read=[str(p) for p in reachable[1:]],
        block_network=True,
        timeout=timeout,
        memory_bytes=memory_bytes,
        virtual_workspace_root=True,
        snapshot_session_dir=None if session_dir is None else str(session),
        snapshot_tracked_paths=None if session_dir is None else [str(workspace)],
    )


def scratch_copy(source: str | os.PathLike[str], dest: str | os.PathLike[str]) -> Path:
    """Copy source to dest, the scratch copy a writing agent works in.

    dest must not exist yet. Symlinks are copied as links, not followed, so a
    link in the source can't point the agent at the original.
    """
    dest = Path(dest)
    shutil.copytree(source, dest, symlinks=True)
    return dest.resolve()
