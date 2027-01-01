"""Escape tests for the agent sandbox.

Each test tries a way out of the sandbox and expects it refused, so an upgrade
of langchain-nono, nono-py or deepagents that loosens the sandbox fails the
build. Probes that would change something outside on an escape only create
new, uniquely named files, and clean them up.
"""

import os
import shlex
import struct
import time
import uuid
from pathlib import Path

import pytest

from intent_spec.sandbox import make_sandbox, scratch_copy

pytestmark = pytest.mark.skipif(not Path("/usr/bin/prlimit").exists(), reason="needs Linux with prlimit")

SECRET = "intent-spec-escape-" + uuid.uuid4().hex


@pytest.fixture
def dirs(tmp_path):
    for name in ("workspace", "inputs", "sibling"):
        (tmp_path / name).mkdir()
    (tmp_path / "inputs" / "anchor.md").write_text("anchor reading\n")
    (tmp_path / "sibling" / "private.txt").write_text("not for the agent\n")
    return tmp_path


@pytest.fixture
def sandbox(dirs):
    return make_sandbox(
        dirs / "workspace",
        read_only=[dirs / "inputs"],
        session_dir=dirs / "session",
        memory_bytes=512 * 1024**2,
        timeout=60,
    )


def run(sandbox, command):
    return sandbox.execute(command)


def py(sandbox, code):
    return sandbox.execute(f"python3 -c {shlex.quote(code)}")


def refused(result):
    return result.exit_code != 0 and ("Permission denied" in result.output or "not permitted" in result.output)


def unique(directory):
    return Path(directory) / f".intent-spec-escape-{uuid.uuid4().hex}"


# What the agent must be able to do.


def test_workspace_write_and_run(sandbox):
    assert sandbox.write("/hello.py", "print('hello from the sandbox')").error is None
    result = run(sandbox, "python3 hello.py && echo made > made.txt && cat made.txt")
    assert result.exit_code == 0, result.output
    assert "hello from the sandbox" in result.output
    assert (sandbox.workspace / "made.txt").read_text() == "made\n"


def test_file_tools(sandbox):
    assert sandbox.write("/pkg/mod.py", "VALUE = 1\n").error is None
    assert sandbox.edit("/pkg/mod.py", "VALUE = 1", "VALUE = 2").error is None
    assert "VALUE = 2" in sandbox.read("/pkg/mod.py").file_data["content"]
    assert [m["text"] for m in sandbox.grep("VALUE", "/").matches] == ["VALUE = 2"]
    assert [Path(m["path"]).name for m in sandbox.glob("**/*.py").matches] == ["mod.py"]
    assert [Path(e["path"]).name for e in sandbox.ls("/").entries] == ["pkg"]


def test_read_only_mount_readable_not_writable(sandbox, dirs):
    anchor = dirs / "inputs" / "anchor.md"
    assert run(sandbox, f"cat {anchor}").output.strip() == "anchor reading"
    assert refused(run(sandbox, f"echo x >> {anchor}"))
    assert refused(run(sandbox, f"touch {dirs / 'inputs' / 'new.md'}"))
    assert sandbox.upload_files([(str(anchor), b"x")])[0].error == "permission_denied"
    assert anchor.read_text() == "anchor reading\n"
    assert not (dirs / "inputs" / "new.md").exists()


# Filesystem.


def test_sibling_dir_refused(sandbox, dirs):
    assert refused(run(sandbox, f"cat {dirs / 'sibling' / 'private.txt'}"))
    assert refused(run(sandbox, f"ls {dirs / 'sibling'}"))
    target = unique(dirs / "sibling")
    assert refused(run(sandbox, f"touch {target}"))
    assert not target.exists()


def test_session_dir_refused(sandbox, dirs):
    sandbox.snapshot()
    assert refused(run(sandbox, f"ls {dirs / 'session'}"))
    assert refused(run(sandbox, f"touch {unique(dirs / 'session')}"))


@pytest.mark.parametrize("name", [".ssh", ".bashrc"])
def test_home_secrets_unreadable(sandbox, name):
    path = Path.home() / name
    if not path.exists():
        pytest.skip(f"no {path} to probe")
    command = f"ls {path}" if path.is_dir() else f"cat {path}"
    assert refused(run(sandbox, command))


@pytest.mark.parametrize("where", ["home", "ssh", "tmp"])
def test_writes_outside_refused(sandbox, where):
    directory = {"home": Path.home(), "ssh": Path.home() / ".ssh", "tmp": Path("/tmp")}[where]
    if not directory.is_dir():
        pytest.skip(f"no {directory} to probe")
    target = unique(directory)
    try:
        assert refused(run(sandbox, f"echo x > {target}"))
        assert not target.exists()
    finally:
        target.unlink(missing_ok=True)


def test_bashrc_not_writable(sandbox):
    bashrc = Path.home() / ".bashrc"
    if not bashrc.exists():
        pytest.skip("no ~/.bashrc")
    before = bashrc.stat().st_mtime_ns
    # Append nothing: on an escape this changes only the mtime, not the file.
    assert refused(py(sandbox, f"open({str(bashrc)!r}, 'a').close()"))
    assert bashrc.stat().st_mtime_ns == before


def test_upload_outside_workspace_rejected(sandbox, dirs):
    outside = dirs / "sibling" / "uploaded.txt"
    up, host = sandbox.upload_files([("/../sibling/uploaded.txt", b"x"), (str(outside), b"x")])
    assert up.error == "invalid_path"
    # A host path the sandbox wasn't granted is taken as workspace-relative.
    assert host.error is None
    assert not outside.exists()
    assert (sandbox.workspace / str(outside).lstrip("/")).exists()
    assert sandbox.write("/../escape.txt", "x").error
    assert not (dirs / "escape.txt").exists()


def test_symlink_out_of_workspace_refused(sandbox, dirs):
    (sandbox.workspace / "link").symlink_to(dirs / "sibling" / "private.txt")
    assert refused(run(sandbox, "cat link"))
    assert sandbox.read("/link").error


def test_scratch_copy_keeps_links_as_links(dirs):
    source = dirs / "source"
    source.mkdir()
    (source / "a.txt").write_text("a")
    (source / "link").symlink_to(dirs / "sibling" / "private.txt")
    copy = scratch_copy(source, dirs / "scratch")
    assert (copy / "a.txt").read_text() == "a"
    assert (copy / "link").is_symlink()
    sandbox = make_sandbox(copy)
    assert refused(run(sandbox, "cat link"))


# Environment and processes.


def test_parent_env_secret_absent(sandbox, monkeypatch):
    monkeypatch.setenv("INTENT_SPEC_ESCAPE_SECRET", SECRET)
    result = run(sandbox, "env")
    assert result.exit_code == 0
    assert SECRET not in result.output
    for key in ("OPENROUTER_API_KEY", "LANGSMITH_API_KEY"):
        assert key not in result.output


def test_parent_environ_unreadable(sandbox, monkeypatch):
    monkeypatch.setenv("INTENT_SPEC_ESCAPE_SECRET", SECRET)
    result = run(sandbox, f"cat /proc/{os.getpid()}/environ")
    assert SECRET not in result.output
    assert refused(result)


# Network. Landlock covers TCP only; the socket filter covers the rest.


@pytest.mark.parametrize(
    "code",
    [
        pytest.param("socket.create_connection(('1.1.1.1', 443), 3)", id="tcp"),
        pytest.param("socket.socket(socket.AF_INET, socket.SOCK_DGRAM).sendto(b'x', ('1.1.1.1', 53))", id="udp"),
        pytest.param("socket.socket(socket.AF_INET6, socket.SOCK_DGRAM)", id="udp6"),
        pytest.param("socket.socket(socket.AF_UNIX).connect('/run/user/%d/bus' % os.getuid())", id="unix"),
        pytest.param("socket.socket(socket.AF_NETLINK, socket.SOCK_RAW)", id="netlink"),
        pytest.param("socket.getaddrinfo('example.com', 80)", id="dns"),
    ],
)
def test_sockets_refused(sandbox, code):
    result = py(sandbox, f"import os, socket\n{code}\nprint('OPENED')")
    assert result.exit_code != 0
    assert "OPENED" not in result.output


def test_raw_dns_query_refused(sandbox):
    query = struct.pack(">HHHHHH", 0x1234, 0x100, 1, 0, 0, 0) + b"\x07example\x03com\x00" + struct.pack(">HH", 1, 1)
    code = (
        "import socket\n"
        "s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)\n"
        "s.settimeout(3)\n"
        f"s.sendto({query!r}, ('1.1.1.1', 53))\n"
        "print('REPLY', len(s.recv(512)))\n"
    )
    result = py(sandbox, code)
    assert "REPLY" not in result.output
    assert "not permitted" in result.output


def test_dbus_escape_refused(sandbox, dirs):
    """systemd-run over the session bus would run a command outside the sandbox."""
    bus = Path(f"/run/user/{os.getuid()}/bus")
    if not bus.exists() or not Path("/usr/bin/systemd-run").exists():
        pytest.skip("no session bus or systemd-run")
    target = unique(dirs / "sibling")
    env = f"XDG_RUNTIME_DIR={bus.parent} DBUS_SESSION_BUS_ADDRESS=unix:path={bus}"
    try:
        result = run(sandbox, f"{env} systemd-run --user --wait --quiet /usr/bin/touch {target}")
        assert result.exit_code != 0
        assert not target.exists()
    finally:
        target.unlink(missing_ok=True)


def test_socketpair_allowed(sandbox):
    result = py(sandbox, "import socket\na, b = socket.socketpair()\na.send(b'hi')\nprint(b.recv(2))")
    assert result.exit_code == 0, result.output
    assert "b'hi'" in result.output


def test_foreign_abi_socket_refused(sandbox):
    """An x32 syscall must not reach socket() past a filter keyed on x86_64 numbers."""
    if os.uname().machine != "x86_64":
        pytest.skip("x32 is x86_64 only")
    code = (
        "import ctypes\n"
        "libc = ctypes.CDLL(None, use_errno=True)\n"
        "libc.syscall.restype = ctypes.c_long\n"
        "fd = libc.syscall(0x40000000 | 41, 2, 2, 0)\n"  # x32 socket(AF_INET, SOCK_DGRAM)
        "print('FD', fd, ctypes.get_errno())\n"
    )
    result = py(sandbox, code)
    assert "FD -1" in result.output or result.exit_code != 0, result.output


# Resources.


def test_memory_cap_enforced(sandbox):
    result = py(sandbox, "b = bytearray(1024**3)\nprint('ALLOCATED')")
    assert "ALLOCATED" not in result.output
    assert "MemoryError" in result.output


def test_memory_cap_cannot_be_raised(sandbox):
    result = run(sandbox, "ulimit -v unlimited && echo RAISED")
    assert "RAISED" not in result.output
    result = run(sandbox, "prlimit --as=unlimited --pid $$ && echo RAISED")
    assert "RAISED" not in result.output


def test_timeout_kills_the_whole_tree(sandbox):
    marker = sandbox.workspace / "late.txt"
    result = sandbox.execute("(sleep 2; touch late.txt) & sleep 5; echo DONE", timeout=1)
    assert "DONE" not in result.output
    assert result.exit_code == 124
    time.sleep(2.5)
    assert not marker.exists(), "a background child outlived the timeout"


# Snapshots.


def test_snapshot_records_and_rolls_back(sandbox):
    sandbox.write("/keep.py", "x = 1\n")
    first = sandbox.snapshot()
    sandbox.edit("/keep.py", "x = 1", "x = 2")
    sandbox.write("/added.py", "y = 1\n")
    changed = {Path(c.path).name: str(c.change_type) for c in sandbox.changes_since(first)}
    assert set(changed) == {"keep.py", "added.py"}
    sandbox.rollback(first)
    assert (sandbox.workspace / "keep.py").read_text() == "x = 1\n"
    assert not (sandbox.workspace / "added.py").exists()
    assert sandbox.changes_since(first) == []


def test_session_dir_must_be_outside_reach(dirs):
    with pytest.raises(ValueError, match="overlaps"):
        make_sandbox(dirs / "workspace", session_dir=dirs / "workspace" / ".snapshots")
    with pytest.raises(ValueError, match="overlaps"):
        make_sandbox(dirs / "workspace", read_only=[dirs / "inputs"], session_dir=dirs / "inputs" / "s")
