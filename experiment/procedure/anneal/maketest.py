"""`make test` as the script runs it: in nono, on a clean copy, with no network
and a time and memory limit (build-protocol.md#who-does-what).

Agents wrote the code `make test` runs (the reference checker, the rules, the
conformance cases), so the script never runs it bare. Each run:

- sees one clean copy of the state, read-write, and nothing else of the run;
- reads the Python environment synced from uv.lock, read-only, with uv
  offline, never syncing, and its cache inside the copy, so nothing the run
  does can reach a later run's packages;
- has no network at all;
- stops at limits.make_test_timeout_s (the whole process tree is killed) and
  limits.make_test_memory_mb (an address-space limit on each process).

Hitting a limit is a failing test, never an infrastructure failure. Only nono
itself failing, or a tool missing, halts the run.

argv(), env() and record() are pure; clean_copy() and run() are the shell.
"""

import os
import resource
import shutil
import signal
import subprocess
import sys
import tempfile
import time
from dataclasses import dataclass
from pathlib import Path

from anneal.agent import PROFILE, InfraError, tool

STATE = ("model", "tests", "reference")  # what a fix may change
BUILD_FILES = ("Makefile", "pyproject.toml", "uv.lock", ".python-version")  # as pins.PINNED["build_files"]
UV_DIR = ".make-test"  # in the copy: uv's cache and the run's temp files
OUTPUT_CAP = 1 << 20  # bytes of output kept; the rest is dropped and marked
PASSED_ENV = ("PATH", "HOME", "LANG", "LC_ALL")


@dataclass
class TestRun:
    """passed is exit code 0 within the limits. limit is "time" when the run
    was stopped at its timeout; a process past the memory limit fails its
    allocation and exits non-zero, which shows only in the output."""

    passed: bool
    exit_code: int | None
    limit: str | None
    output: str
    seconds: float
    argv: list[str]
    timeout_s: int
    memory_mb: int
    doc: str | None = None

    def record(self) -> dict:
        """The run as the records keep it, such as an attempt's make-test.json."""
        return {
            "passed": self.passed, "exit_code": self.exit_code, "limit": self.limit,
            "doc": self.doc, "seconds": self.seconds, "timeout_s": self.timeout_s,
            "memory_mb": self.memory_mb, "argv": self.argv, "output": self.output,
        }


# --- pure parts ---------------------------------------------------------------


def python_home(venv: Path) -> Path:
    """The install the environment's interpreter belongs to, for read access."""
    return Path(os.path.realpath(venv / "bin" / "python")).parent.parent


def argv(nono: str, copy: Path, venv: Path, doc: str | None = None) -> list[str]:
    """nono around `make test [DOC=doc]`: the copy read-write, the environment
    and its interpreter read-only, no network."""
    make = ["make", "test"] + ([f"DOC={doc}"] if doc else [])
    return [nono, "run", "--silent", "--profile", str(PROFILE), "--block-net",
            "--allow", str(copy), "--read", str(venv), "--read", str(python_home(venv)),
            "--"] + make


def env(copy: Path, venv: Path) -> dict[str, str]:
    """The sandboxed run's environment: uv pointed at the read-only
    environment, offline, never syncing or downloading, its cache in the copy."""
    e = {k: os.environ[k] for k in PASSED_ENV if k in os.environ}
    e.update(uv_env(venv))
    e.update({
        "UV_CACHE_DIR": str(copy / UV_DIR / "cache"),
        "TMPDIR": str(copy / UV_DIR / "tmp"),
    })
    return e


def uv_env(venv: Path) -> dict[str, str]:
    """uv on the read-only environment: offline, never syncing or
    downloading, and Python writing no bytecode into the copy. The cache
    and temp directories are the caller's to place."""
    return {
        "UV_PROJECT_ENVIRONMENT": str(venv),
        "UV_NO_SYNC": "1",
        "UV_OFFLINE": "1",
        "UV_PYTHON_DOWNLOADS": "never",
        "PYTHONDONTWRITEBYTECODE": "1",
    }


def nono_failed(exit_code: int, output: str) -> bool:
    """nono itself failed (a bad profile, a grant it can't make, a missing
    program) rather than the program it ran: it exits 1 and says so first."""
    return exit_code == 1 and output.startswith("nono: ")


def check_doc(copy: Path, doc: str | None) -> None:
    """A document to check is a regular file inside the copy, named relative
    to it: the sandbox can read nothing else."""
    if doc is None:
        return
    p = Path(doc)
    if p.is_absolute() or ".." in p.parts:
        raise ValueError(f"DOC={doc}: name the document relative to the copy")
    if not (copy / p).is_file() or (copy / p).is_symlink():
        raise ValueError(f"DOC={doc}: no regular file there in the copy")


# --- shell --------------------------------------------------------------------


def clean_copy(state: Path, build_root: Path, dst: Path) -> Path:
    """A fresh copy of the state's model/, tests/ and reference/, and the build
    files from build_root, as plain regular files. Anything else in the state
    (a link, a device) is a bug in the script, never copied."""
    if dst.exists():
        raise InfraError(f"{dst} exists already: a clean copy is always fresh")
    dst.mkdir(parents=True)
    for part in STATE:
        for src in sorted((state / part).rglob("*")):
            rel = src.relative_to(state)
            if "__pycache__" in rel.parts:
                continue
            if src.is_symlink() or not (src.is_file() or src.is_dir()):
                raise InfraError(f"the state holds {rel}, which isn't a regular file")
            if src.is_dir():
                (dst / rel).mkdir(parents=True, exist_ok=True)
            else:
                (dst / rel).parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(src, dst / rel)
    for name in BUILD_FILES:
        shutil.copyfile(build_root / name, dst / name)
    return dst


def _limit_memory(memory_mb: int):
    limit = memory_mb << 20

    def apply():
        resource.setrlimit(resource.RLIMIT_AS, (limit, limit))
    return apply


def _read_capped(f) -> str:
    f.seek(0)
    data = f.read(OUTPUT_CAP + 1)
    text = data[:OUTPUT_CAP].decode(errors="replace")
    if len(data) > OUTPUT_CAP:
        text += f"\n[output past {OUTPUT_CAP} bytes dropped]\n"
    return text


def run(copy: Path, timeout_s: int | None, memory_mb: int | None, tools: dict,
        doc: str | None = None, venv: Path | None = None) -> TestRun:
    """`make test [DOC=doc]` in nono on `copy`, within the limits. venv is the
    environment synced from uv.lock; by default the one anneal runs in."""
    if not timeout_s or not memory_mb:
        raise InfraError("limits.make_test_timeout_s and make_test_memory_mb must be set in config.json")
    venv = Path(venv or sys.prefix)
    if not (venv / "pyvenv.cfg").is_file():
        raise InfraError(f"{venv} isn't a virtual environment")
    for name in ("make", "uv"):
        if not shutil.which(name):
            raise InfraError(f"{name} isn't installed")
    check_doc(copy, doc)
    nono, _ = tool("nono", tools.get("nono"))
    for d in ("cache", "tmp"):
        (copy / UV_DIR / d).mkdir(parents=True, exist_ok=True)

    cmd = argv(nono, copy, venv, doc)
    limit, exit_code = None, None
    t0 = time.monotonic()
    # Output goes to a file outside the copy, never into the script's memory
    # whole: the code that writes it is the agents'.
    with tempfile.TemporaryFile() as out:
        proc = subprocess.Popen(cmd, cwd=copy, env=env(copy, venv), stdin=subprocess.DEVNULL,
                                stdout=out, stderr=subprocess.STDOUT,
                                start_new_session=True, preexec_fn=_limit_memory(memory_mb))
        try:
            exit_code = proc.wait(timeout=timeout_s)
        except subprocess.TimeoutExpired:
            os.killpg(proc.pid, signal.SIGKILL)
            proc.wait()
            limit = "time"
        seconds = round(time.monotonic() - t0, 1)
        output = _read_capped(out)
    shutil.rmtree(copy / UV_DIR, ignore_errors=True)

    if exit_code is not None and nono_failed(exit_code, output):
        raise InfraError(f"nono couldn't run make test: {output.strip()[:500]}")
    return TestRun(passed=exit_code == 0, exit_code=exit_code, limit=limit, output=output,
                   seconds=seconds, argv=cmd, timeout_s=timeout_s, memory_mb=memory_mb, doc=doc)
