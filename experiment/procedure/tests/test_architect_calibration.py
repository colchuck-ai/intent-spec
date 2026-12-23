"""The architect's calibration cases are well-formed: each bundle is one a real
step could hand the architect, and each expectation can be checked against it.

Running the architect on the cases and scoring it is not tested here.
"""

import json
import shutil
import subprocess
import sys
from pathlib import Path

import jsonschema
import pytest
import yaml

REPO = Path(__file__).resolve().parents[3]
SKILLS = REPO / "experiment/materials/skills"
CAL = REPO / "experiment/materials/calibration/architect"
CASES = sorted(p for p in (CAL / "cases").iterdir() if p.is_dir())
STATES = sorted(p for p in (CAL / "states").iterdir() if p.is_dir())

NEEDS = {
    "plan": ("findings", "writeups"),
    "revise": ("findings", "writeups", "brief.json", "reviews.json"),
    "check": ("brief.json", "attempt/diff.patch", "attempt/make-test.json"),
    "replan": ("findings", "writeups", "brief.json", "attempt/diff.patch", "attempt/make-test.json", "attempt/verdicts.json"),
}


def schema(skill: str) -> dict:
    return json.loads((SKILLS / skill / "output.schema.json").read_text())


def validator(skill: str, definition: str) -> jsonschema.Draft202012Validator:
    """A validator for one $defs entry of a skill's output schema."""
    whole = schema(skill)
    return jsonschema.Draft202012Validator({"$defs": whole["$defs"], "$ref": f"#/$defs/{definition}"})


def assert_valid(v: jsonschema.Draft202012Validator, value, where: str):
    errors = [f"{'/'.join(map(str, e.absolute_path)) or '(root)'}: {e.message}" for e in v.iter_errors(value)]
    assert not errors, f"{where}: " + "; ".join(errors)


def build(root: Path, state: Path) -> Path:
    """A checkable copy of a state: the repository's reference checker with the state's files over it."""
    shutil.copytree(REPO / "reference", root / "reference", ignore=shutil.ignore_patterns("__pycache__"))
    for part in ("model", "tests"):
        shutil.copytree(state / part, root / part)
    shutil.copytree(state / "reference", root / "reference", dirs_exist_ok=True)
    return root


def check(root: Path, *docs: str) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, "reference/check.py", *docs], cwd=root, capture_output=True, text=True)


def case_yaml(case: Path) -> dict:
    return yaml.safe_load((case / "case.yaml").read_text())


def findings(case: Path) -> dict[str, dict]:
    return {p.stem: json.loads(p.read_text()) for p in sorted((case / "findings").glob("*.json"))}


def writeups(case: Path) -> dict[str, dict]:
    return {p.stem: json.loads(p.read_text()) for p in sorted((case / "writeups").glob("*.json"))}


def strings(value):
    """Every key and string value in a JSON value."""
    if isinstance(value, dict):
        for k, v in value.items():
            yield k
            yield from strings(v)
    elif isinstance(value, list):
        for v in value:
            yield from strings(v)
    elif isinstance(value, str):
        yield value


def ids(case: Path):
    return pytest.mark.parametrize("case", case, ids=lambda p: p.name)


@pytest.mark.parametrize("state", STATES, ids=lambda p: p.name)
def test_state_passes_make_test(state, tmp_path):
    assert (state / "reference/rules.py").is_file(), "a state holds its own reference/rules.py"
    out = check(build(tmp_path, state))
    assert out.returncode == 0, out.stdout


@ids(CASES)
def test_case_is_well_formed(case):
    meta = case_yaml(case)
    assert_valid(jsonschema.Draft202012Validator(json.loads((CAL / "case.schema.json").read_text())), meta, "case.yaml")
    assert (CAL / "states" / meta["state"]).is_dir(), f"no state {meta['state']}"
    for need in NEEDS[meta["mode"]]:
        assert (case / need).exists(), f"a {meta['mode']} case needs {need}"
    assert (meta["settings"]["attempt"] is None) == (meta["mode"] in ("plan", "revise"))


@ids(CASES)
def test_expectations_name_the_bundle(case):
    meta, found = case_yaml(case), findings(case)
    expect = meta["expect"]
    mode = meta["mode"]
    if mode == "check":
        assert expect["status"] in ("checked", "broken") and set(expect) <= {"status", "accepted"}
    else:
        assert expect["status"] != "checked" and "accepted" not in expect
    for key in ("took_on", "escalated"):
        sets = expect.get(key, {})
        named = [i for v in sets.values() for i in v]
        assert set(named) <= set(found), f"{key} names findings not in the bundle: {set(named) - set(found)}"
        assert not set(sets.get("includes", [])) & set(sets.get("excludes", [])), f"{key}: an id both included and excluded"
    if mode == "replan" or mode == "revise":
        brief = json.loads((case / "brief.json").read_text())
        last = {t["finding"] for t in brief["took_on"]}
        took = expect.get("took_on", {})
        assert set(took.get("exactly", took.get("includes", []))) <= last, "a revision never takes on a finding the last brief didn't"


@ids([c for c in CASES if (c / "findings").exists()])
def test_findings_are_real_findings(case):
    v = validator("reviewer", "finding")
    meta, cited = case_yaml(case), writeups(case)
    state = CAL / "states" / meta["state"]
    for fid, f in findings(case).items():
        assert f["id"] == fid
        assert fid.startswith(f"m{f['measurement']:03d}-{f['persona']}-")
        assert (SKILLS / f["persona"] / "SKILL.md").is_file(), f"{fid}: no persona {f['persona']}"
        body = {k: v_ for k, v_ in f.items() if k not in ("id", "measurement", "persona")}
        assert_valid(v, body, fid)
        assert set(f["writeups"]) <= set(cited), f"{fid} cites a write-up not in the bundle"
        path, _, pointer = f["target"].partition("#")
        assert (state / path).is_file(), f"{fid}: target {path} not in the state"
        for e in f["evidence"]:
            source, _, rest = e["from"].partition(":")
            q = e["quote"]
            if source == "writeup":
                assert any(q in s for s in strings(cited[rest]["writeup"])), f"{fid}: {q!r} not in write-up {rest}"
            elif source == "cannot-express":
                assert any(q in c["what"] for c in cited[rest]["cannot_express"]), f"{fid}: {q!r} not in {rest}'s list"
            elif source == "test-output":
                assert q in cited[rest]["test_output"], f"{fid}: {q!r} not in {rest}'s test output"
            elif source == "model":
                file = rest.partition("#")[0]
                assert q in (state / file).read_text(), f"{fid}: {q!r} not in {file}"
            else:
                pytest.fail(f"{fid}: calibration evidence from {source} isn't checked")


@ids([c for c in CASES if (c / "writeups").exists()])
def test_writeups_carry_their_real_test_output(case, tmp_path):
    root = build(tmp_path, CAL / "states" / case_yaml(case)["state"])
    (root / "writeups").mkdir()
    for product, w in writeups(case).items():
        assert w["product"] == product
        assert set(w) == {"product", "writeup", "test_output", "sources", "cannot_express"}
        assert_valid(jsonschema.Draft202012Validator(schema("author")), {"sources": w["sources"], "cannot_express": w["cannot_express"], "observations": ""}, product)
        (root / "writeups" / f"{product}.json").write_text(json.dumps(w["writeup"], indent=2))
        out = check(root, f"writeups/{product}.json")
        assert out.stdout == w["test_output"], f"{product}: recorded test output differs from a fresh run"


@ids([c for c in CASES if (c / "brief.json").exists()])
def test_brief_is_a_real_brief(case):
    brief = json.loads((case / "brief.json").read_text())
    assert_valid(validator("architect", "brief"), brief, "brief.json")
    if (case / "findings").exists():
        assert {t["finding"] for t in brief["took_on"]} <= set(findings(case)), "the brief takes on a finding not in the bundle"


def quoted(diff: str, quote: str) -> bool:
    lines = diff.splitlines()
    want = quote.split("\n")
    return any(lines[i:i + len(want)] == want for i in range(len(lines)))


@ids([c for c in CASES if (c / "attempt/diff.patch").exists()])
def test_attempt_replays(case, tmp_path):
    root = build(tmp_path, CAL / "states" / case_yaml(case)["state"])
    diff = (case / "attempt/diff.patch").read_text()
    applied = subprocess.run(["git", "apply", "-"], input=diff, cwd=root, capture_output=True, text=True)
    assert applied.returncode == 0, applied.stderr
    out = check(root)
    recorded = json.loads((case / "attempt/make-test.json").read_text())
    assert recorded == {"passed": out.returncode == 0, "output": out.stdout}, "recorded make test differs from a fresh run"
    if (case / "attempt/verdicts.json").exists():
        verdicts = json.loads((case / "attempt/verdicts.json").read_text())
        assert set(verdicts) == {"architect", "checkers"}
        assert_valid(validator("architect", "verdict"), verdicts["architect"], "architect verdict")
        brief = json.loads((case / "brief.json").read_text())
        judged = set()
        for persona, vs in verdicts["checkers"].items():
            for v in vs:
                assert_valid(validator("checker", "check_verdict"), v, persona)
                assert findings(case)[v["finding"]]["persona"] == persona
                judged.add(v["finding"])
        assert judged == {t["finding"] for t in brief["took_on"]}, "every finding the brief takes on has one checker verdict"
        for v in [verdicts["architect"], *(v for vs in verdicts["checkers"].values() for v in vs)]:
            for q in v["diff"]:
                assert quoted(diff, q), f"{q!r} isn't whole lines of the diff"
