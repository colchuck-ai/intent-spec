"""Bundles: the directory each agent call reads, and nothing more (build-protocol.md#who-does-what).

Each builder writes one call's bundle from the run's records and returns the
Call that runs it. A bundle holds only what its role's skill says it gets.
"""

import json
from pathlib import Path

from anneal import panel
from anneal.agent import Call

SKILLS = Path("experiment/materials/skills")
ANCHORS = Path("experiment/materials/anchors")


class BundleError(Exception):
    """The records can't make the bundle the skill describes."""


def _write_json(path: Path, value) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, indent=2, sort_keys=True) + "\n")


def persona_readings(root: Path, persona: str) -> list[str]:
    """The readings a persona's skill names in its metadata, by name."""
    meta = panel.frontmatter((root / SKILLS / persona / "SKILL.md").read_text()).get("metadata") or {}
    if meta.get("role") != "persona":
        raise BundleError(f"{persona} isn't a persona skill")
    return (meta.get("anchors") or "").split()


def _readings(root: Path, bundle: Path, persona: str) -> None:
    for name in persona_readings(root, persona):
        src = root / ANCHORS / f"{name}.md"
        if not src.is_file():
            raise BundleError(f"{persona} names a reading {name} that doesn't exist")
        dst = bundle / "anchors" / f"{name}.md"
        dst.parent.mkdir(parents=True, exist_ok=True)
        dst.write_text(src.read_text())


def checker(root: Path, bundle: Path, *, call_id: str, mode: str, persona: str, brief: dict,
            findings: list[dict], diff: str | None = None, make_test: dict | None = None,
            model: str, timeout_s: int, token_cap: int) -> Call:
    """A checker call as one filing persona (the checker skill, What you get).

    `findings` are every finding the brief takes on; the persona's own are
    split from the others here. In check, the diff and the script's make test
    result go in too."""
    if mode not in ("review", "check"):
        raise BundleError(f"a checker's mode is review or check, not {mode}")
    if mode == "check" and (diff is None or make_test is None):
        raise BundleError("a check bundle needs the diff and the make test result")
    if bundle.exists() and any(bundle.iterdir()):
        raise BundleError(f"{bundle} isn't empty")
    taken = {t["finding"] for t in brief.get("took_on", [])}
    by_id = {f["id"]: f for f in findings}
    if missing := sorted(taken - by_id.keys()):
        raise BundleError(f"the brief takes on findings the records don't hold: {', '.join(missing)}")
    own = [by_id[i] for i in sorted(taken) if by_id[i]["persona"] == persona]
    if not own:
        raise BundleError(f"the brief takes on none of {persona}'s findings")
    others = [by_id[i] for i in sorted(taken) if by_id[i]["persona"] != persona]

    bundle.mkdir(parents=True, exist_ok=True)
    _write_json(bundle / "settings.json", {"mode": mode})
    _write_json(bundle / "brief.json", brief)
    for f in own:
        _write_json(bundle / "findings" / f"{f['id']}.json", f)
    for f in others:
        _write_json(bundle / "other-findings" / f"{f['id']}.json", f)
    _readings(root, bundle, persona)
    if mode == "check":
        (bundle / "attempt").mkdir()
        (bundle / "attempt" / "diff.patch").write_text(diff)
        _write_json(bundle / "attempt" / "make-test.json", make_test)

    return Call(
        call_id=call_id, role="checker", persona=persona, model=model,
        skills=(root / SKILLS / "checker" / "SKILL.md", root / SKILLS / persona / "SKILL.md"),
        schema=root / SKILLS / "checker" / "output.schema.json",
        bundle=bundle, timeout_s=timeout_s, token_cap=token_cap,
    )
