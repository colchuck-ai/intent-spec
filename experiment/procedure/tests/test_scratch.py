import os
from pathlib import Path

import pytest

from anneal import scratch
from anneal.agent import InfraError

ROOT = Path(__file__).resolve().parents[3]


@pytest.fixture
def state(tmp_path):
    """A small state: one file in each folder, a file without a final newline."""
    s = tmp_path / "state"
    for part, name, text in [("model", "schema.json", "{}\n"), ("tests", "cases.yaml", "[]\n"),
                             ("reference", "rules.py", "RULES = {}")]:
        (s / part).mkdir(parents=True)
        (s / part / name).write_text(text)
    return s


@pytest.fixture
def copy(state, tmp_path):
    return scratch.make(state, ROOT, tmp_path / "scratch")


# --- the write-up ----------------------------------------------------------------


def test_take_write_up_reads_only_the_named_file(copy):
    (copy / "write-up.yaml").write_text("product: x\n")
    (copy / "model" / "schema.json").write_text("changed\n")  # dropped unread
    assert scratch.take_write_up(copy, "write-up.yaml") == "product: x\n"


def test_take_write_up_refuses_a_missing_or_linked_write_up(copy, tmp_path):
    with pytest.raises(scratch.Refused):
        scratch.take_write_up(copy, "write-up.yaml")
    (tmp_path / "elsewhere.yaml").write_text("x\n")
    (copy / "write-up.yaml").symlink_to(tmp_path / "elsewhere.yaml")
    with pytest.raises(scratch.Refused):
        scratch.take_write_up(copy, "write-up.yaml")


@pytest.mark.parametrize("path", ["/etc/passwd", "../state/model/schema.json"])
def test_take_write_up_takes_a_path_in_the_copy_only(copy, path):
    with pytest.raises(ValueError):
        scratch.take_write_up(copy, path)


# --- the diff --------------------------------------------------------------------


def test_no_change_is_an_empty_diff(state, copy):
    assert scratch.take_diff(state, ROOT, copy) == ""


def test_diff_applies_to_a_clean_copy_and_rebuilds_the_change(state, copy, tmp_path):
    (copy / "model" / "schema.json").write_text('{"type": "object"}\n')
    (copy / "reference" / "rules.py").write_text("RULES = {'r1': 1}\n")  # adds the final newline
    (copy / "tests" / "cases.yaml").unlink()
    (copy / "tests" / "new").mkdir()
    (copy / "tests" / "new" / "case.yaml").write_text("- valid\n")
    (copy / "tests" / "empty.yaml").write_text("")
    diff = scratch.take_diff(state, ROOT, copy)
    assert "a/model/schema.json" in diff and "deleted file mode" in diff and "new file mode" in diff

    again = scratch.make(state, ROOT, tmp_path / "again", diff)
    for part in scratch.STATE:
        got = {p.relative_to(again).as_posix(): p.read_bytes() for p in (again / part).rglob("*") if p.is_file()}
        want = {p.relative_to(copy).as_posix(): p.read_bytes() for p in (copy / part).rglob("*") if p.is_file()}
        assert got == want


def test_a_diff_is_cumulative_over_attempts(state, copy, tmp_path):
    (copy / "model" / "schema.json").write_text("one\n")
    first = scratch.take_diff(state, ROOT, copy)
    second_copy = scratch.make(state, ROOT, tmp_path / "attempt-2", first)
    (second_copy / "model" / "extra.json").write_text("two\n")
    second = scratch.take_diff(state, ROOT, second_copy)
    assert "model/schema.json" in second and "model/extra.json" in second


@pytest.mark.parametrize("change", [
    lambda c: (c / "Makefile").write_text("test:\n\ttrue\n"),
    lambda c: (c / "notes.txt").write_text("scratch\n"),
    lambda c: (c / ".claude").mkdir(),
    lambda c: (c / "model" / "link.json").symlink_to("/etc/passwd"),
    lambda c: os.mkfifo(c / "model" / "pipe"),
    lambda c: (c / "pyproject.toml").unlink(),
])
def test_diff_refuses_anything_outside_the_three_folders_or_not_a_regular_file(state, copy, change):
    change(copy)
    with pytest.raises(scratch.Refused):
        scratch.take_diff(state, ROOT, copy)


def test_diff_refuses_a_binary_file(state, copy):
    (copy / "model" / "blob.bin").write_bytes(b"\x00\x01\x02\xff" * 10)
    with pytest.raises(scratch.Refused):
        scratch.take_diff(state, ROOT, copy)


def test_a_diff_that_does_not_apply_is_refused(state, copy, tmp_path):
    with pytest.raises(scratch.Refused):
        scratch.apply("diff --git a/model/x b/model/x\n--- a/model/x\n+++ b/model/x\n@@ -1 +1 @@\n-no\n+yes\n", copy)


def test_a_recorded_diff_that_no_longer_applies_halts(state, tmp_path):
    bad = "diff --git a/model/x b/model/x\n--- a/model/x\n+++ b/model/x\n@@ -1 +1 @@\n-no\n+yes\n"
    with pytest.raises(InfraError):
        scratch.make(state, ROOT, tmp_path / "s", bad)


def test_git_reads_none_of_the_hosts_config(monkeypatch):
    env = scratch._git_env()
    assert env["GIT_CONFIG_GLOBAL"] == os.devnull and env["GIT_CONFIG_NOSYSTEM"] == "1"
