import json
from pathlib import Path

import pytest

from anneal import bundles

REPO = Path(__file__).resolve().parents[3]


def finding(fid: str) -> dict:
    return {"id": fid, "persona": fid.split("-", 1)[1].rsplit("-", 1)[0], "severity": "Major"}


BRIEF = {
    "change": "Add a time window to objective.",
    "took_on": [{"finding": "m010-operations-1", "how": "..."}, {"finding": "m010-privacy-2", "how": "..."}],
    "refactors": [],
    "loosened": [],
}
FINDINGS = [finding("m010-operations-1"), finding("m010-privacy-2"), finding("m010-legal-1")]


def build(tmp_path, **kw):
    args = dict(call_id="c1", mode="review", persona="operations", brief=BRIEF, findings=FINDINGS,
                model="claude-x", timeout_s=60, token_cap=1000)
    args.update(kw)
    return bundles.checker(REPO, tmp_path / "bundle", **args)


def test_review_bundle_splits_own_and_other_findings(tmp_path):
    call = build(tmp_path)
    b = tmp_path / "bundle"
    assert json.loads((b / "settings.json").read_text()) == {"mode": "review"}
    assert [p.name for p in (b / "findings").iterdir()] == ["m010-operations-1.json"]
    assert [p.name for p in (b / "other-findings").iterdir()] == ["m010-privacy-2.json"]
    assert not (b / "attempt").exists()
    assert call.persona == "operations" and call.skills[0].parent.name == "checker"


def test_review_bundle_leaves_out_findings_the_brief_doesnt_take_on(tmp_path):
    build(tmp_path)
    assert "m010-legal-1" not in "".join(p.name for p in (tmp_path / "bundle").rglob("*"))


def test_review_bundle_holds_the_personas_readings_and_no_others(tmp_path):
    build(tmp_path)
    names = sorted(p.stem for p in (tmp_path / "bundle" / "anchors").iterdir())
    assert names == sorted(bundles.persona_readings(REPO, "operations")) and names


def test_check_bundle_carries_the_attempt(tmp_path):
    build(tmp_path, mode="check", diff="--- a\n+++ b\n", make_test={"passed": True, "output": "ok\n"})
    assert (tmp_path / "bundle" / "attempt" / "diff.patch").read_text() == "--- a\n+++ b\n"


def test_check_bundle_needs_the_diff(tmp_path):
    with pytest.raises(bundles.BundleError, match="diff"):
        build(tmp_path, mode="check")


def test_refuses_a_persona_the_brief_doesnt_take_on(tmp_path):
    with pytest.raises(bundles.BundleError, match="legal"):
        build(tmp_path, persona="legal")


def test_refuses_a_brief_that_takes_on_an_unrecorded_finding(tmp_path):
    with pytest.raises(bundles.BundleError, match="m010-privacy-2"):
        build(tmp_path, findings=[finding("m010-operations-1")])


def test_refuses_a_non_empty_bundle_dir(tmp_path):
    (tmp_path / "bundle").mkdir()
    (tmp_path / "bundle" / "stale").write_text("x")
    with pytest.raises(bundles.BundleError, match="isn't empty"):
        build(tmp_path)
