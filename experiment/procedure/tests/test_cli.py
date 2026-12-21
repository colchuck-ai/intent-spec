import json
import shutil
from pathlib import Path

import pytest

from anneal import cli

ROOT = Path(__file__).resolve().parents[3]
FIXTURES = Path(__file__).parent / "fixtures"


@pytest.fixture
def at_root(monkeypatch):
    monkeypatch.chdir(ROOT)


def test_size_of_s0_is_zero(at_root, capsys):
    assert cli.main(["size"]) == 0
    assert capsys.readouterr().out.strip() == "0"


def test_panel_passes_on_the_repositorys_skills(at_root, capsys):
    assert cli.main(["panel"]) == 0
    assert "14 personas" in capsys.readouterr().out


def test_panel_fails_on_a_broken_panel(tmp_path, monkeypatch, capsys):
    for rel in ["experiment/materials/config.json", "experiment/materials/anchors", "experiment/materials/skills"]:
        src, dst = ROOT / rel, tmp_path / rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        (shutil.copytree if src.is_dir() else shutil.copy)(src, dst)
    skill = tmp_path / "experiment/materials/skills/privacy/SKILL.md"
    skill.write_text(skill.read_text().replace("LINDDUN-E1 ", "LINDDUN-E999 ", 1))
    monkeypatch.chdir(tmp_path)
    assert cli.main(["panel"]) == 1
    err = capsys.readouterr().err
    assert "privacy: LINDDUN-E999 is in none of its readings (linddun)" in err
    assert "LINDDUN-E1 (linddun) is in no persona's items or excluded" in err


def test_status_of_a_run(at_root, capsys):
    assert cli.main(["status", str(FIXTURES / "run")]) == 0
    out = capsys.readouterr().out
    assert "current state: h1 (E 90)" in out
    assert "measured steps: 1" in out
    assert "next: attempt step 3, attempt 2" in out
    assert "for the owner:" in out
    assert "needs a runtime metric (INV-1)" in out


def test_status_of_an_ended_run(at_root, tmp_path, capsys):
    run = tmp_path / "run"
    run.mkdir()
    lines = (FIXTURES / "run/events.jsonl").read_text().splitlines()[:11]
    ended = {"seq": 12, "type": "run-ended", "about": "events.jsonl", "state": "h1",
             "data": {"reason": "stuck", "T": 9.77}}
    (run / "events.jsonl").write_text("\n".join(lines + [json.dumps(ended)]) + "\n")
    assert cli.main(["status", str(run)]) == 0
    out = capsys.readouterr().out
    assert "ended: stuck" in out
    assert "next: choose the output: final (final h1, best h1)" in out


def test_status_drops_an_unterminated_last_line(at_root, tmp_path, capsys):
    run = tmp_path / "run"
    run.mkdir()
    text = (FIXTURES / "run/events.jsonl").read_text()
    (run / "events.jsonl").write_text(text + '{"seq": 99, "type": "meas')
    assert cli.main(["status", str(run)]) == 0
    captured = capsys.readouterr()
    assert "unterminated last line" in captured.err
    assert "next: attempt step 3, attempt 2" in captured.out


def test_status_reports_a_broken_log(at_root, tmp_path, capsys):
    run = tmp_path / "run"
    run.mkdir()
    lines = (FIXTURES / "run/events.jsonl").read_text().splitlines()
    (run / "events.jsonl").write_text("\n".join([lines[0], lines[2]]) + "\n")
    assert cli.main(["status", str(run)]) == 1
    assert "seq" in capsys.readouterr().err
