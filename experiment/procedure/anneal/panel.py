"""The panel check: anneal refuses a run unless every persona's items exist in
its readings and together the personas cover every item (build-protocol.md#panel).

errors() is pure over parsed persona metadata and reading item IDs; load() is
the thin reader of experiment/materials/skills/ and anchors/.
"""

import re
from pathlib import Path

import yaml

# The fixed panel, in the protocol's order.
PANEL = (
    "product-management", "jobs-to-be-done", "job-executor", "architecture", "threat-modeling",
    "risk-management", "privacy", "governance", "compliance", "legal", "operations",
    "change-steward", "agent-user", "simplicity-advocate",
)

SKILLS = Path("experiment/materials/skills")
ANCHORS = Path("experiment/materials/anchors")

ITEM = re.compile(r"^- \*\*([A-Z][A-Z0-9]*-[ERC]\d+)\.", re.MULTILINE)
FRONTMATTER = re.compile(r"\A---\n(.*?)\n---\n", re.DOTALL)


def reading_items(text: str) -> list[str]:
    """Item IDs a reading defines: one per item bullet, `- **C4-E3. Name.** ...`."""
    return ITEM.findall(text)


def frontmatter(text: str) -> dict:
    m = FRONTMATTER.match(text)
    return (yaml.safe_load(m.group(1)) or {}) if m else {}


def _ids(value: str | None) -> list[str]:
    return (value or "").split()


def errors(personas: dict[str, dict], readings: dict[str, set[str]]) -> list[str]:
    """Every way the panel breaks the protocol's rules, or [] if it doesn't."""
    out = []
    for name in sorted(personas.keys() - set(PANEL)):
        out.append(f"panel: {name} is not one of the protocol's personas")
    for name in sorted(set(PANEL) - personas.keys()):
        out.append(f"panel: {name} is missing")

    covered: set[str] = set()
    for name in sorted(personas):
        meta = personas[name]
        missing = [k for k in ("anchors", "items") if k not in meta]
        if missing:
            out += [f"{name}: metadata has no {k}" for k in missing]
            continue
        anchors, items, excluded = _ids(meta["anchors"]), _ids(meta["items"]), _ids(meta.get("excluded"))
        if not anchors:
            if items or "excluded" in meta:
                out.append(f"{name}: has items or excluded but no anchors")
            continue
        known: set[str] = set()
        for a in anchors:
            if a in readings:
                known |= readings[a]
            else:
                out.append(f"{name}: no reading named {a}")
        for i in items + excluded:
            if i not in known:
                out.append(f"{name}: {i} is in none of its readings ({' '.join(anchors)})")
        for i in sorted(set(items) & set(excluded)):
            out.append(f"{name}: {i} is in both items and excluded")
        covered |= (set(items) | set(excluded)) & known

    for reading in sorted(readings):
        for i in sorted(readings[reading], key=_item_order):
            if i not in covered:
                out.append(f"{i} ({reading}) is in no persona's items or excluded")
    return out


def _item_order(item: str) -> tuple:
    prefix, rest = item.rsplit("-", 1)
    return prefix, "ERC".index(rest[0]), int(rest[1:])


def load(root: Path) -> tuple[dict[str, dict], dict[str, set[str]]]:
    """Persona metadata by skill directory name, and item IDs by reading name."""
    personas = {}
    for skill in sorted((root / SKILLS).glob("*/SKILL.md")):
        meta = frontmatter(skill.read_text()).get("metadata") or {}
        if meta.get("role") == "persona":
            personas[skill.parent.name] = meta
    readings = {
        path.stem: set(reading_items(path.read_text()))
        for path in sorted((root / ANCHORS).glob("*.md"))
        if path.name != "README.md"
    }
    return personas, readings
