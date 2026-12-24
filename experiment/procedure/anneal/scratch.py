"""Scratch copies: where the author and the fixer work, and what the script
takes back from them (build-protocol.md#who-does-what).

A scratch copy is the state's model/, tests/ and reference/ with the build
files, as plain files with no git (maketest.clean_copy). The script takes
from it only what the call may produce:

- the author's write-up, at the path its settings name; anything else the
  author changed is dropped unread;
- the fixer's diff to model/, tests/ and reference/, as a git patch. A scratch
  copy holding anything but directories and regular files, a changed build
  file, or a file outside those folders is refused, and the attempt fails.

A refusal says the call broke the rules, so it fails the attempt; it never
halts the run.
"""

import os
import shutil
import subprocess
import tempfile
from pathlib import Path

from anneal.agent import InfraError
from anneal.maketest import BUILD_FILES, STATE, clean_copy

GIT_IDENT = ["-c", "user.name=anneal", "-c", "user.email=anneal@localhost", "-c", "core.autocrlf=false"]


class Refused(Exception):
    """The scratch copy holds something the call may not produce."""


def _git_env() -> dict[str, str]:
    """git reading none of the host's configuration or hooks."""
    env = {k: os.environ[k] for k in ("PATH", "HOME", "LANG") if k in os.environ}
    env.update({"GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_NOSYSTEM": "1"})
    return env


def _git(cwd: Path, *args: str, input: str | None = None) -> str:
    p = subprocess.run(["git", *GIT_IDENT, *args], cwd=cwd, env=_git_env(), input=input,
                       capture_output=True, text=True)
    if p.returncode != 0:
        raise subprocess.CalledProcessError(p.returncode, ["git", *args], p.stdout, p.stderr)
    return p.stdout


def make(state: Path, build_root: Path, dst: Path, diff: str | None = None) -> Path:
    """A fresh scratch copy of the state, with `diff` applied if given: a
    fixer's later attempt starts from its change so far, and nothing else of
    the last attempt survives."""
    clean_copy(state, build_root, dst)
    if diff:
        try:
            apply(diff, dst)
        except Refused as e:
            raise InfraError(f"a recorded diff no longer applies to the state: {e}") from None
    return dst


def apply(diff: str, dst: Path) -> None:
    """Apply a diff from take_diff to a copy of the state it was taken from."""
    if not diff.strip():
        return
    try:
        _git(dst, "apply", "--whitespace=nowarn", "-", input=diff)
    except subprocess.CalledProcessError as e:
        raise Refused(f"the diff doesn't apply: {e.stderr.strip()[:500]}") from None


def take_write_up(scratch: Path, path: str) -> str:
    """The author's write-up, and nothing else of its scratch copy."""
    p = Path(path)
    if p.is_absolute() or ".." in p.parts:
        raise ValueError(f"{path}: a write-up path is relative to the scratch copy")
    f = scratch / p
    if f.is_symlink() or not f.is_file():
        raise Refused(f"no write-up at {path}, or it isn't a regular file")
    try:
        return f.read_text()
    except UnicodeDecodeError:
        raise Refused(f"the write-up at {path} isn't UTF-8 text") from None


def check(state: Path, build_root: Path, scratch: Path) -> None:
    """Refuse a scratch copy that changed anything a fixer may not change:
    every entry a directory or a regular file, nothing at its top but the
    three folders and the build files, and the build files unchanged."""
    for p in sorted(scratch.rglob("*")):
        if p.is_symlink() or not (p.is_dir() or p.is_file()):
            raise Refused(f"{p.relative_to(scratch)} isn't a regular file or a directory")
    allowed = set(STATE) | set(BUILD_FILES)
    for p in sorted(scratch.iterdir()):
        if p.name not in allowed:
            raise Refused(f"{p.name} is outside model/, tests/ and reference/")
    for name in STATE:
        if not (scratch / name).is_dir():
            raise Refused(f"{name}/ is gone")
    for name in BUILD_FILES:
        f = scratch / name
        if not f.is_file() or f.read_bytes() != (build_root / name).read_bytes():
            raise Refused(f"the build file {name} changed")


def take_diff(state: Path, build_root: Path, scratch: Path) -> str:
    """The fixer's change to model/, tests/ and reference/ as a git patch from
    the state, after check(). Empty when nothing changed."""
    check(state, build_root, scratch)
    with tempfile.TemporaryDirectory() as tmp:
        repo = Path(tmp)
        _git(repo, "init", "-q")
        for name in STATE:
            shutil.copytree(state / name, repo / name, ignore=shutil.ignore_patterns("__pycache__"))
        _git(repo, "add", "-A", "--", *STATE)
        _git(repo, "commit", "-q", "--allow-empty", "-m", "state")
        for name in STATE:
            shutil.rmtree(repo / name)
            shutil.copytree(scratch / name, repo / name)
        _git(repo, "add", "-A", "--", *STATE)
        diff = _git(repo, "diff", "--cached", "--binary", "--no-color", "--no-renames", "HEAD")
    if "\nGIT binary patch\n" in diff or diff.startswith("GIT binary patch"):
        raise Refused("the change holds a file that isn't text")
    return diff
