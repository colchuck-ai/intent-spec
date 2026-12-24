import shutil
import sys
from pathlib import Path

import pytest

from anneal import maketest
from anneal.agent import PROFILE, InfraError

ROOT = Path(__file__).resolve().parents[3]
VENV = Path(sys.prefix)


# --- pure parts ----------------------------------------------------------------


def test_argv_grants_the_copy_and_the_environment_and_blocks_the_network(tmp_path):
    a = maketest.argv("nono", tmp_path, VENV, "write-up.yaml")
    assert a[a.index("--profile") + 1] == str(PROFILE)
    assert "--block-net" in a and "--allow-domain" not in a and "--credential" not in a
    assert a[a.index("--allow") + 1] == str(tmp_path) and a.count("--allow") == 1
    reads = [a[i + 1] for i, x in enumerate(a) if x == "--read"]
    assert reads == [str(VENV), str(maketest.python_home(VENV))]
    assert a[a.index("--") + 1:] == ["make", "test", "DOC=write-up.yaml"]


def test_argv_without_a_document_runs_plain_make_test(tmp_path):
    assert maketest.argv("nono", tmp_path, VENV)[-2:] == ["make", "test"]


def test_env_keeps_uv_offline_and_its_cache_in_the_copy(tmp_path, monkeypatch):
    monkeypatch.setenv("ANTHROPIC_API_KEY", "sk-planted")
    e = maketest.env(tmp_path, VENV)
    assert "ANTHROPIC_API_KEY" not in e
    assert e["UV_PROJECT_ENVIRONMENT"] == str(VENV)
    assert e["UV_NO_SYNC"] == e["UV_OFFLINE"] == "1"
    assert e["UV_CACHE_DIR"].startswith(str(tmp_path)) and e["TMPDIR"].startswith(str(tmp_path))


@pytest.mark.parametrize("code, output, failed", [
    (1, "nono: Profile read error at /x.json", True),
    (1, "0 problem(s)\nnono: later", False),
    (2, "nono: something", False),
    (0, "", False),
])
def test_nono_failed_only_when_nono_says_so_first(code, output, failed):
    assert maketest.nono_failed(code, output) is failed


@pytest.mark.parametrize("doc", ["/etc/passwd", "../outside.yaml", "missing.yaml"])
def test_check_doc_refuses_anything_but_a_file_in_the_copy(tmp_path, doc):
    with pytest.raises(ValueError):
        maketest.check_doc(tmp_path, doc)


def test_record_holds_what_the_panel_reads():
    r = maketest.TestRun(False, None, "time", "out", 3.0, ["nono"], 3, 256, "w.yaml").record()
    assert r["limit"] == "time" and r["passed"] is False and r["doc"] == "w.yaml" and r["output"] == "out"


# --- clean copy ----------------------------------------------------------------


def test_clean_copy_holds_the_state_and_the_build_files_only(tmp_path):
    dst = maketest.clean_copy(ROOT, ROOT, tmp_path / "copy")
    assert sorted(p.name for p in dst.iterdir()) == sorted(maketest.STATE + maketest.BUILD_FILES)
    assert (dst / "reference" / "check.py").read_bytes() == (ROOT / "reference" / "check.py").read_bytes()
    assert not list(dst.rglob("__pycache__"))


def test_clean_copy_refuses_a_link_in_the_state(tmp_path):
    state = tmp_path / "state"
    for part in maketest.STATE:
        (state / part).mkdir(parents=True)
    (state / "model" / "link").symlink_to("/etc/passwd")
    with pytest.raises(InfraError):
        maketest.clean_copy(state, ROOT, tmp_path / "copy")


def test_clean_copy_is_always_fresh(tmp_path):
    (tmp_path / "copy").mkdir()
    with pytest.raises(InfraError):
        maketest.clean_copy(ROOT, ROOT, tmp_path / "copy")


def test_run_refuses_unset_limits(tmp_path):
    with pytest.raises(InfraError):
        maketest.run(tmp_path, None, 256, {})


# --- in the sandbox (needs nono) ---------------------------------------------------

needs_nono = pytest.mark.skipif(not shutil.which("nono"), reason="nono isn't installed")


@pytest.fixture
def copy(tmp_path):
    return maketest.clean_copy(ROOT, ROOT, tmp_path / "copy")


def plant(copy: Path, script: str) -> None:
    """Make the copy's check.py run `script` first: agent-written code."""
    check = copy / "reference" / "check.py"
    check.write_text(script + "\n" + check.read_text())


def run(copy, timeout_s=60, memory_mb=512, doc=None):
    return maketest.run(copy, timeout_s, memory_mb, {}, doc=doc)


@needs_nono
def test_make_test_passes_on_the_state(copy):
    r = run(copy)
    assert r.passed and r.exit_code == 0 and r.limit is None, r.output
    assert "0 problem(s)" in r.output
    assert not (copy / maketest.UV_DIR).exists()


@needs_nono
def test_make_test_checks_a_document_in_the_copy(copy):
    (copy / "write-up.yaml").write_text("not: [valid\n")
    r = run(copy, doc="write-up.yaml")
    assert not r.passed and r.limit is None and r.doc == "write-up.yaml"


@needs_nono
def test_a_failing_check_is_a_failing_test(copy):
    plant(copy, "import sys; print('planted failure'); sys.exit(1)")
    r = run(copy)
    assert not r.passed and r.limit is None and "planted failure" in r.output


@needs_nono
def test_the_timeout_is_a_failing_test_and_kills_the_tree(copy):
    plant(copy, "import subprocess, time; subprocess.Popen(['sleep', '300']); time.sleep(300)")
    r = run(copy, timeout_s=3)
    assert not r.passed and r.limit == "time" and r.exit_code is None
    assert r.seconds < 30
    import subprocess
    left = subprocess.run(["pgrep", "-x", "-f", "sleep 300"], capture_output=True, text=True).stdout
    assert not left.strip()


@needs_nono
def test_the_memory_limit_is_a_failing_test(copy):
    plant(copy, "x = bytearray(1 << 30)")
    r = run(copy, memory_mb=256)
    assert not r.passed and r.limit is None and "MemoryError" in r.output


@needs_nono
def test_make_test_has_no_network(copy):
    plant(copy, "import socket; socket.create_connection(('1.1.1.1', 443), timeout=5)")
    r = run(copy)
    assert not r.passed and "PermissionError" in r.output


@needs_nono
def test_make_test_writes_nowhere_but_its_copy(copy, tmp_path):
    target = tmp_path / "planted.txt"
    plant(copy, f"open({str(target)!r}, 'w').write('planted')")
    r = run(copy)
    assert not r.passed and "PermissionError" in r.output and not target.exists()


@needs_nono
def test_make_test_cannot_write_to_the_environment(copy):
    target = VENV / "planted.txt"
    plant(copy, f"open({str(target)!r}, 'w').write('planted')")
    r = run(copy)
    assert not r.passed and "PermissionError" in r.output and not target.exists()


@needs_nono
def test_output_is_capped(copy, monkeypatch):
    monkeypatch.setattr(maketest, "OUTPUT_CAP", 1000)
    plant(copy, "print('x' * 100000)")
    r = run(copy)
    assert len(r.output) < 2000 and "dropped" in r.output
