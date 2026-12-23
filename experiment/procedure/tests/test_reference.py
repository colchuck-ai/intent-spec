"""The reference checker on S0: it passes, and it fails on each planted defect."""

import json
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[3]


@pytest.fixture
def s0(tmp_path):
    for part in ("model", "tests", "reference"):
        shutil.copytree(REPO / part, tmp_path / part, ignore=shutil.ignore_patterns("__pycache__"))
    return tmp_path


def allow_version(root: Path):
    """Give the copy's schema a version property, for rules to check."""
    path = root / "model/draft/schema/intent.schema.json"
    schema = json.loads(path.read_text())
    schema["properties"] = {"version": {"type": "string"}}
    path.write_text(json.dumps(schema))


def check(root: Path, *docs: str):
    return subprocess.run(
        [sys.executable, str(root / "reference/check.py"), *docs],
        capture_output=True, text=True, cwd=root,
    )


def add_rule(root, rule: str, function: str | None = None, case: str | None = None):
    allow_version(root)
    catalog = root / "model/draft/rules/rules.yaml"
    catalog.write_text(catalog.read_text().replace("rules: []", "rules:\n" + rule))
    if function:
        with (root / "reference/rules.py").open("a") as f:
            f.write("\n" + function)
    if case:
        (root / "tests/draft/invalid/planted.yaml").write_text(case)


RULE = """  - id: version-not-zero
    severity: error
    statement: A document's version is never "0".
    hint: Give the document a real version.
"""
FUNCTION = """
def version_not_zero(document):
    if document.get("version") == "0":
        yield "/version", "version is 0"
"""
CASE = """description: Version 0.
document: {version: "0"}
expect:
  - rule: version-not-zero
    at: /version
"""


def test_s0_passes(s0):
    out = check(s0)
    assert out.returncode == 0, out.stdout


def test_make_test_passes_on_the_repository():
    out = subprocess.run(["make", "test"], capture_output=True, text=True, cwd=REPO)
    assert out.returncode == 0, out.stdout + out.stderr


def test_a_complete_rule_passes(s0):
    add_rule(s0, RULE, FUNCTION, CASE)
    out = check(s0)
    assert out.returncode == 0, out.stdout


def test_rule_with_no_case_and_no_reason_fails(s0):
    add_rule(s0, RULE, FUNCTION)
    out = check(s0)
    assert out.returncode == 1 and "no invalid case and no noCase" in out.stdout


def test_no_case_reason_passes_and_a_stale_one_fails(s0):
    add_rule(s0, RULE + "    noCase: Planted for the test.\n", FUNCTION)
    assert check(s0).returncode == 0
    (s0 / "tests/draft/invalid/planted.yaml").write_text(CASE)
    out = check(s0)
    assert out.returncode == 1 and "drop its noCase" in out.stdout


def test_rule_with_no_function_fails(s0):
    add_rule(s0, RULE, case=CASE)
    out = check(s0)
    assert out.returncode == 1 and "has no checker function version_not_zero" in out.stdout


def test_function_with_no_rule_fails(s0):
    with (s0 / "reference/rules.py").open("a") as f:
        f.write(FUNCTION)
    out = check(s0)
    assert out.returncode == 1 and "is not a catalog rule" in out.stdout


def test_expect_naming_no_rule_fails(s0):
    (s0 / "tests/draft/invalid/planted.yaml").write_text(CASE)
    out = check(s0)
    assert out.returncode == 1 and "no catalog rule version-not-zero" in out.stdout


def test_expect_naming_no_schema_path_fails(s0):
    (s0 / "tests/draft/invalid/planted.yaml").write_text(
        "description: x\ndocument: {owner: x}\n"
        "expect:\n  - schema: /properties/owner\n    at: ''\n"
    )
    out = check(s0)
    assert out.returncode == 1 and "no place /properties/owner in the schema" in out.stdout


def test_invalid_case_must_report_exactly_what_it_expects(s0):
    add_rule(s0, RULE, FUNCTION, CASE.replace('version: "0"', 'version: "1"'))
    out = check(s0)
    assert out.returncode == 1 and "not reported" in out.stdout


def test_malformed_catalog_fails(s0):
    add_rule(s0, RULE.replace("    hint: Give the document a real version.\n", ""), FUNCTION, CASE)
    out = check(s0)
    assert out.returncode == 1 and "'hint' is a required property" in out.stdout


def test_duplicate_key_fails(s0):
    doc = s0 / "writeup.yaml"
    doc.write_text("version: '1'\nversion: '2'\n")
    out = check(s0, str(doc))
    assert out.returncode == 1 and "duplicate key 'version'" in out.stdout


def test_unquoted_date_stays_a_string(s0):
    allow_version(s0)
    doc = s0 / "writeup.yaml"
    doc.write_text("version: 2026-12-19\n")
    assert check(s0, str(doc)).returncode == 0


def test_document_breaking_a_rule_reports_its_id_pointer_and_hint(s0):
    add_rule(s0, RULE, FUNCTION, CASE)
    doc = s0 / "writeup.yaml"
    doc.write_text("version: '0'\n")
    out = check(s0, str(doc))
    assert out.returncode == 1
    assert "writeup.yaml: /version: rule version-not-zero (error): version is 0 Hint: Give the document a real version." in out.stdout


def test_a_warning_does_not_fail(s0):
    add_rule(s0, RULE.replace("severity: error", "severity: warning"), FUNCTION, CASE)
    doc = s0 / "writeup.yaml"
    doc.write_text("version: '0'\n")
    out = check(s0, str(doc))
    assert out.returncode == 0 and "warning: " in out.stdout


def define_objective(root: Path):
    """Give the copy's schema an objective reached through $ref, with a keyword beside the $ref."""
    path = root / "model/draft/schema/intent.schema.json"
    schema = json.loads(path.read_text())
    schema["properties"] = {
        "objectives": {"type": "object", "additionalProperties": {"$ref": "#/$defs/objective"}},
        "lead": {"$ref": "#/$defs/name", "minLength": 2},
    }
    schema["$defs"] = {
        "objective": {"type": "object", "properties": {"targetPercent": {"maximum": 100}}},
        "name": {"$ref": "#/$defs/text"},
        "text": {"type": "string", "maxLength": 3},
    }
    path.write_text(json.dumps(schema))


def plant_case(root: Path, document: str, *expects: tuple[str, str]):
    lines = "".join(f"  - schema: {s}\n    at: {a}\n" for s, a in expects)
    (root / "tests/draft/invalid/planted.yaml").write_text(f"description: x\ndocument: {document}\nexpect:\n{lines}")


def test_a_keyword_through_a_ref_is_named_where_it_is_written(s0):
    define_objective(s0)
    plant_case(s0, "{objectives: {a: {targetPercent: 200}}}",
               ("/$defs/objective/properties/targetPercent/maximum", "/objectives/a/targetPercent"))
    out = check(s0)
    assert out.returncode == 0, out.stdout


def test_keywords_beside_and_through_nested_refs_are_told_apart(s0):
    define_objective(s0)
    plant_case(s0, "{lead: x}", ("/properties/lead/minLength", "/lead"))
    assert check(s0).returncode == 0, check(s0).stdout
    plant_case(s0, "{lead: long}", ("/$defs/text/maxLength", "/lead"))
    out = check(s0)
    assert out.returncode == 0, out.stdout


def test_the_path_with_the_ref_dropped_is_no_place_in_the_schema(s0):
    define_objective(s0)
    plant_case(s0, "{objectives: {a: {targetPercent: 200}}}",
               ("/properties/objectives/additionalProperties/properties/targetPercent/maximum", "/objectives/a/targetPercent"))
    out = check(s0)
    assert out.returncode == 1 and "no place /properties/objectives/additionalProperties" in out.stdout
