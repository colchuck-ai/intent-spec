"""The run's pins: hashes of every input a run is judged by (build-protocol.md#records).

measure-000/draw.json records them, and every later measurement refuses to
start if any differ. A change to a pinned input is a protocol change and takes
effect only in a new run.
"""

import hashlib
import json
import os
import platform
import shutil
import subprocess
from pathlib import Path

# Each pin hashes these paths, relative to the repository root.
PINNED: dict[str, tuple[str, ...]] = {
    "s0": ("model", "tests", "reference"),
    "build_files": ("Makefile", "pyproject.toml", "uv.lock", ".python-version"),
    "config": ("experiment/materials/config.json",),
    "inputs": ("experiment/materials/products/inputs.json",),
    "skills": ("experiment/materials/skills",),  # call schemas included
    "anchors": ("experiment/materials/anchors",),
    "protocol": ("experiment/procedure/build-protocol.md",),
    "anneal": ("experiment/procedure/anneal",),
}

IGNORED_DIRS = {"__pycache__"}
IGNORED_SUFFIXES = {".pyc"}


class PinMismatch(Exception):
    """A pinned input differs from the run's pins."""

    def __init__(self, differs: list[str]):
        self.differs = differs
        super().__init__(
            "pinned inputs differ from the run's pins in measure-000: "
            + ", ".join(differs)
            + ". A changed input is a protocol change: start a new run."
        )


def _entries(root: Path, rel: str):
    """(path, digest) for every file under rel, a missing path included as such."""
    path = root / rel
    if path.is_symlink():
        yield rel, "symlink:" + os.readlink(path)
    elif path.is_file():
        yield rel, hashlib.sha256(path.read_bytes()).hexdigest()
    elif path.is_dir():
        for child in sorted(path.iterdir(), key=lambda p: p.name):
            if child.name in IGNORED_DIRS or child.suffix in IGNORED_SUFFIXES:
                continue
            yield from _entries(root, f"{rel}/{child.name}")
    else:
        yield rel, "missing"


def tree_hash(root: Path, paths: tuple[str, ...]) -> str:
    """sha256 over each file's path and content hash, in path order."""
    h = hashlib.sha256()
    for rel in paths:
        for name, digest in _entries(root, rel):
            h.update(f"{name}\0{digest}\n".encode())
    return h.hexdigest()


def tool_versions() -> dict:
    """Versions of the tools actually running this anneal."""
    uv = None
    if exe := shutil.which("uv"):
        out = subprocess.run([exe, "--version"], capture_output=True, text=True)
        if out.returncode == 0:
            uv = out.stdout.split()[1]
    return {"python": platform.python_version(), "uv": uv}


def compute(root: Path, tools: dict | None = None) -> dict:
    pins = {name: tree_hash(root, paths) for name, paths in PINNED.items()}
    pins["tools"] = tool_versions() if tools is None else tools
    return pins


def differences(expected: dict, actual: dict) -> list[str]:
    """Names of the pins that differ, tool versions by tool."""
    differs = []
    for key in sorted(expected.keys() | actual.keys()):
        a, b = expected.get(key), actual.get(key)
        if key == "tools" and isinstance(a, dict) and isinstance(b, dict):
            differs += [f"tools.{t}" for t in sorted(a.keys() | b.keys()) if a.get(t) != b.get(t)]
        elif a != b:
            differs.append(key)
    return differs


def measure_dir(run_dir: Path, measurement: int) -> Path:
    return run_dir / f"measure-{measurement:03d}"


def write_draw(run_dir: Path, measurement: int, products: list, pins: dict | None = None) -> Path:
    """Write measure-NNN/draw.json. Measurement 0 carries the run's pins; no other does."""
    if (measurement == 0) != (pins is not None):
        raise ValueError("measure-000's draw.json carries the run's pins, and only it does")
    record = {"measurement": measurement, "products": products}
    if pins is not None:
        record["pins"] = pins
    path = measure_dir(run_dir, measurement) / "draw.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(record, indent=2, sort_keys=True) + "\n")
    tmp.replace(path)
    return path


def run_pins(run_dir: Path) -> dict:
    return json.loads((measure_dir(run_dir, 0) / "draw.json").read_text())["pins"]


def require_unchanged(run_dir: Path, root: Path, tools: dict | None = None) -> None:
    """Raise PinMismatch unless every pinned input matches the run's pins."""
    if differs := differences(run_pins(run_dir), compute(root, tools)):
        raise PinMismatch(differs)
