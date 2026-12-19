import json
from pathlib import Path

import pytest

from anneal import pins

TOOLS = {"python": "3.14.4", "uv": "0.13.6"}


@pytest.fixture
def repo(tmp_path):
    """A minimal tree with a file under every pin."""
    for rel in [
        "model/schema/draft/intent.schema.json",
        "tests/draft/valid/.keep",
        "reference/check.py",
        "Makefile",
        "pyproject.toml",
        "experiment/materials/config.json",
        "experiment/materials/products/inputs.json",
        "experiment/materials/skills/author/SKILL.md",
        "experiment/materials/anchors/c4.md",
        "experiment/procedure/build-protocol.md",
        "experiment/procedure/anneal/core.py",
    ]:
        p = tmp_path / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(rel)
    return tmp_path


def start_run(repo: Path) -> Path:
    run = repo / "experiment/results/runs/r1"
    pins.write_draw(run, 0, ["p1", "p2", "p3"], pins.compute(repo, TOOLS))
    return run


def test_measure_000_records_every_pin(repo):
    run = start_run(repo)
    record = json.loads((run / "measure-000/draw.json").read_text())
    assert record["measurement"] == 0 and record["products"] == ["p1", "p2", "p3"]
    assert set(record["pins"]) == set(pins.PINNED) | {"tools"}
    assert record["pins"]["tools"] == TOOLS


def test_only_measure_000_carries_pins(repo):
    run = start_run(repo)
    with pytest.raises(ValueError):
        pins.write_draw(run, 0, [])
    with pytest.raises(ValueError):
        pins.write_draw(run, 1, [], pins.compute(repo, TOOLS))
    assert "pins" not in json.loads(pins.write_draw(run, 1, ["p4"]).read_text())


def test_unchanged_inputs_pass(repo):
    run = start_run(repo)
    pins.require_unchanged(run, repo, TOOLS)


def test_config_change_is_refused(repo):
    run = start_run(repo)
    (repo / "experiment/materials/config.json").write_text('{"changed": true}')
    with pytest.raises(pins.PinMismatch) as e:
        pins.require_unchanged(run, repo, TOOLS)
    assert e.value.differs == ["config"]
    assert "new run" in str(e.value)


@pytest.mark.parametrize(
    "rel, pin",
    [
        ("model/schema/draft/intent.schema.json", "s0"),
        ("Makefile", "build_files"),
        ("experiment/materials/products/inputs.json", "inputs"),
        ("experiment/materials/skills/author/SKILL.md", "skills"),
        ("experiment/materials/anchors/c4.md", "anchors"),
        ("experiment/procedure/build-protocol.md", "protocol"),
        ("experiment/procedure/anneal/core.py", "anneal"),
    ],
)
def test_any_pinned_change_is_refused(repo, rel, pin):
    run = start_run(repo)
    (repo / rel).write_text("edited")
    with pytest.raises(pins.PinMismatch) as e:
        pins.require_unchanged(run, repo, TOOLS)
    assert e.value.differs == [pin]


def test_added_and_removed_files_are_refused(repo):
    run = start_run(repo)
    (repo / "experiment/materials/skills/new").mkdir()
    (repo / "experiment/materials/skills/new/SKILL.md").write_text("x")
    (repo / "reference/check.py").unlink()
    with pytest.raises(pins.PinMismatch) as e:
        pins.require_unchanged(run, repo, TOOLS)
    assert e.value.differs == ["s0", "skills"]


def test_bytecode_caches_are_ignored(repo):
    run = start_run(repo)
    cache = repo / "experiment/procedure/anneal/__pycache__"
    cache.mkdir()
    (cache / "core.cpython-314.pyc").write_bytes(b"\0")
    pins.require_unchanged(run, repo, TOOLS)


def test_tool_version_change_is_refused(repo):
    run = start_run(repo)
    with pytest.raises(pins.PinMismatch) as e:
        pins.require_unchanged(run, repo, {**TOOLS, "python": "3.14.5"})
    assert e.value.differs == ["tools.python"]


def test_a_file_moved_between_pinned_paths_changes_the_hash(repo):
    before = pins.tree_hash(repo, ("model", "tests"))
    (repo / "model/schema/draft/intent.schema.json").rename(repo / "tests/draft/intent.schema.json")
    assert pins.tree_hash(repo, ("model", "tests")) != before
