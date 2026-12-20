from pathlib import Path

import pytest

from anneal import panel

ROOT = Path(__file__).resolve().parents[3]

READING = """# Example

## Elements

- **EX-E1. Thing.** A thing. [s1]
- **EX-E2. Other.** Another. [s2]

## Relationships

- **EX-R1. Links.** Thing links Other. [s3]

## Constraints

- **EX-C1. Must.** Every Thing links an Other. [s4]

## Reading notes

- Not an item: **EX-E9** is mentioned here but isn't defined.
"""


def persona(anchors="", items="", excluded=None):
    meta = {"role": "persona", "anchors": anchors, "items": items}
    if excluded is not None:
        meta["excluded"] = excluded
    return meta


def full_panel(**overrides):
    personas = {name: persona() for name in panel.PANEL}
    personas.update(overrides)
    return personas


READINGS = {"ex": {"EX-E1", "EX-E2", "EX-R1", "EX-C1"}}


def test_reading_items_reads_only_item_bullets():
    assert panel.reading_items(READING) == ["EX-E1", "EX-E2", "EX-R1", "EX-C1"]


def test_reading_items_reads_multi_part_prefixes():
    assert panel.reading_items("- **SP30-E12. Threat.** x [y]\n- **DFD-R3. Flow.** x [y]\n") == ["SP30-E12", "DFD-R3"]


def test_frontmatter_reads_metadata():
    text = '---\nname: x\nmetadata:\n  role: persona\n  anchors: "ex"\n  items: "EX-E1"\n---\n# X\n'
    assert panel.frontmatter(text)["metadata"] == {"role": "persona", "anchors": "ex", "items": "EX-E1"}


def test_frontmatter_of_a_file_without_one():
    assert panel.frontmatter("# X\n") == {}


def test_a_covering_panel_has_no_errors():
    personas = full_panel(privacy=persona("ex", "EX-E1 EX-E2 EX-R1", "EX-C1"))
    assert panel.errors(personas, READINGS) == []


def test_an_uncovered_item_is_an_error():
    personas = full_panel(privacy=persona("ex", "EX-E1 EX-E2 EX-R1"))
    assert panel.errors(personas, READINGS) == ["EX-C1 (ex) is in no persona's items or excluded"]


def test_an_item_split_across_personas_is_covered():
    personas = full_panel(privacy=persona("ex", "EX-E1 EX-E2"), legal=persona("ex", "EX-R1 EX-C1"))
    assert panel.errors(personas, READINGS) == []


def test_an_unknown_item_is_an_error():
    personas = full_panel(privacy=persona("ex", "EX-E1 EX-E2 EX-R1 EX-C1 EX-E7"))
    assert panel.errors(personas, READINGS) == ["privacy: EX-E7 is in none of its readings (ex)"]


def test_an_item_from_a_reading_the_persona_does_not_carry_is_an_error():
    readings = {**READINGS, "other": {"OT-E1"}}
    personas = full_panel(privacy=persona("ex", "EX-E1 EX-E2 EX-R1 EX-C1 OT-E1"),
                          legal=persona("other", "OT-E1"))
    assert panel.errors(personas, readings) == ["privacy: OT-E1 is in none of its readings (ex)"]


def test_an_unknown_reading_is_an_error():
    personas = full_panel(privacy=persona("ex nope", "EX-E1 EX-E2 EX-R1 EX-C1"))
    assert panel.errors(personas, READINGS) == ["privacy: no reading named nope"]


def test_an_item_both_reviewed_and_excluded_is_an_error():
    personas = full_panel(privacy=persona("ex", "EX-E1 EX-E2 EX-R1 EX-C1", "EX-C1"))
    assert panel.errors(personas, READINGS) == ["privacy: EX-C1 is in both items and excluded"]


def test_a_persona_without_anchors_has_no_items():
    personas = full_panel(privacy=persona("ex", "EX-E1 EX-E2 EX-R1 EX-C1"),
                          legal=persona("", "EX-E1"))
    assert "legal: has items or excluded but no anchors" in panel.errors(personas, READINGS)


def test_a_persona_without_anchors_has_no_excluded_key():
    personas = full_panel(privacy=persona("ex", "EX-E1 EX-E2 EX-R1 EX-C1"),
                          legal=persona("", "", ""))
    assert "legal: has items or excluded but no anchors" in panel.errors(personas, READINGS)


def test_missing_metadata_keys_are_errors():
    personas = full_panel(privacy=persona("ex", "EX-E1 EX-E2 EX-R1 EX-C1"),
                          legal={"role": "persona", "anchors": ""})
    assert panel.errors(personas, READINGS) == ["legal: metadata has no items"]


def test_the_panel_is_the_protocols_fourteen():
    personas = full_panel(privacy=persona("ex", "EX-E1 EX-E2 EX-R1 EX-C1"))
    del personas["legal"]
    personas["astrology"] = persona()
    assert panel.errors(personas, READINGS) == [
        "panel: astrology is not one of the protocol's personas",
        "panel: legal is missing",
    ]


def test_load_reads_persona_skills_and_readings(tmp_path):
    skills = tmp_path / "experiment/materials/skills"
    anchors = tmp_path / "experiment/materials/anchors"
    (skills / "privacy").mkdir(parents=True)
    (skills / "author").mkdir()
    anchors.mkdir(parents=True)
    (skills / "privacy/SKILL.md").write_text(
        '---\nname: privacy\nmetadata:\n  role: persona\n  anchors: "ex"\n  items: "EX-E1"\n---\n')
    (skills / "author/SKILL.md").write_text("---\nname: author\nmetadata:\n  role: author\n---\n")
    (anchors / "ex.md").write_text(READING)
    (anchors / "README.md").write_text("- **NOT-E1. Readme.** x [y]\n")
    personas, readings = panel.load(tmp_path)
    assert personas == {"privacy": {"role": "persona", "anchors": "ex", "items": "EX-E1"}}
    assert readings == {"ex": {"EX-E1", "EX-E2", "EX-R1", "EX-C1"}}


def test_the_repositorys_panel_covers_every_anchor():
    assert panel.errors(*panel.load(ROOT)) == []
