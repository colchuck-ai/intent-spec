"""A run's state, rebuilt by replaying its events (build-protocol.md#records),
and what the run does next (#the-algorithm, #stopping, #output).

replay() is a function of the event list alone; stop() and next_action() add
config.json's values. Numbering: seq and steps count from 1, measurements from
0 (measure-000 is S0's).
"""

import json
import math
from dataclasses import dataclass, field
from importlib import resources

import jsonschema

from anneal import core


class ReplayError(Exception):
    """The events break the protocol or their schema."""


@dataclass
class Step:
    number: int
    j: int
    T: float
    took_on: list[str] | None = None  # None until the brief is planned; a revision may drop findings
    attempts: list[bool] = field(default_factory=list)  # per attempt: the architect and every checker accepted
    last_verdicts: dict[str, bool] = field(default_factory=dict)
    neighbour: str | None = None
    neighbour_E: float | None = None
    neighbour_findings: list[dict] | None = None


@dataclass
class RunState:
    current: str | None = None
    E: float | None = None
    findings: list[dict] = field(default_factory=list)
    j: int = 0
    fails: int = 0
    remeasures: int = 0
    best: str | None = None
    E_best: float | None = None
    since_best: int = 0
    next_measurement: int = 0
    next_step: int = 1
    step: Step | None = None
    for_owner: list[dict] = field(default_factory=list)
    journal_length: int = 0
    ended: str | None = None
    output_E: dict[str, list[float]] = field(default_factory=lambda: {"final": [], "best": []})
    output: str | None = None
    last_seq: int = 0


@dataclass
class Action:
    kind: str  # measure, step, plan, attempt, fail-step, judge, end, choose-output, done
    detail: dict = field(default_factory=dict)


_validator = None


def _validate(event: dict) -> None:
    global _validator
    if _validator is None:
        schema = json.loads(resources.files("anneal").joinpath("events.schema.json").read_text())
        _validator = jsonschema.Draft202012Validator(schema)
    errors = sorted(_validator.iter_errors(event), key=lambda e: list(e.absolute_path))
    if errors:
        e = errors[0]
        raise ReplayError(f"/{'/'.join(map(str, e.absolute_path))}: {e.message}")


def _same(a: float, b: float) -> bool:
    return math.isclose(a, b, rel_tol=1e-9, abs_tol=1e-9)


def _require(cond: bool, message: str) -> None:
    if not cond:
        raise ReplayError(message)


# --- event handlers ---------------------------------------------------------------


def _measured(rs: RunState, d: dict, state: str) -> None:
    _require(d["measurement"] == rs.next_measurement,
             f"measurement {d['measurement']} is out of order (expected {rs.next_measurement})")
    _require(core.severity_counts(d["findings"]) == {k: v for k, v in d["counts"].items() if v},
             "counts don't match the findings")
    purpose = d["purpose"]
    if purpose == "start":
        _require(rs.current is None, "a second start measurement")
        rs.current, rs.E, rs.findings = state, d["E"], d["findings"]
        rs.best, rs.E_best, rs.since_best = state, d["E"], 0
    elif purpose == "remeasure":
        _require(rs.current is not None and rs.ended is None and rs.step is None,
                 "a re-measurement outside the loop")
        rs.E, rs.findings = d["E"], d["findings"]
        rs.remeasures, rs.fails = rs.remeasures + 1, 0
    elif purpose == "neighbour":
        st = rs.step
        _require(st is not None and st.neighbour is None, "a neighbour measured outside a step")
        _require(bool(st.attempts) and st.attempts[-1], "a neighbour measured before its fix was accepted")
        _require("candidate" in d, "a neighbour measurement without its candidate hash")
        st.neighbour, st.neighbour_E, st.neighbour_findings = d["candidate"], d["E"], d["findings"]
    else:  # output
        _require(rs.ended is not None and rs.output is None, "an output measurement before the run ended")
        _require(d.get("candidate") in ("final", "best"), "an output measurement must name final or best")
        _require(rs.current != rs.best, "an output measurement when the final state is the best state")
        rs.output_E[d["candidate"]].append(d["E"])
    rs.next_measurement += 1


def _step_started(rs: RunState, d: dict) -> None:
    _require(rs.current is not None, "a step before the start measurement")
    _require(rs.ended is None, "a step after the run ended")
    _require(rs.step is None, f"step {d['step']} started inside step {rs.step and rs.step.number}")
    _require(d["step"] == rs.next_step, f"step {d['step']} is out of order (expected {rs.next_step})")
    _require(d["j"] == rs.j, f"step {d['step']} has j {d['j']}, but {rs.j} steps were measured")
    rs.step = Step(d["step"], d["j"], d["T"])


def _open_step(rs: RunState, d: dict) -> Step:
    st = rs.step
    _require(st is not None and st.number == d["step"], f"step {d['step']} isn't the open step")
    return st


def _step_planned(rs: RunState, d: dict) -> None:
    st = _open_step(rs, d)
    _require(st.took_on is None, f"step {d['step']} planned twice")
    have = {f["id"] for f in rs.findings}
    for fid in d["took_on"]:
        _require(fid in have, f"step {d['step']} took on {fid}, which the current state doesn't have")
    st.took_on = list(d["took_on"])


def _fix_checked(rs: RunState, d: dict) -> None:
    st = _open_step(rs, d)
    _require(st.took_on is not None, "a fix checked before its step was planned")
    _require(st.neighbour is None, "a fix checked after its neighbour was measured")
    _require(not st.attempts or not st.attempts[-1], "an attempt after every check passed")
    _require(d["attempt"] == len(st.attempts) + 1,
             f"attempt {d['attempt']} is out of order (expected {len(st.attempts) + 1})")
    for fid in d["took_on"]:
        _require(fid in st.took_on, f"attempt {d['attempt']} takes on {fid}, which the brief didn't")
    verdicts = {}
    for v in d["verdicts"]:
        _require(v["finding"] in d["took_on"], f"a verdict on {v['finding']}, which the brief doesn't take on")
        verdicts[v["finding"]] = v["accepted"]
    st.took_on = list(d["took_on"])
    st.last_verdicts = verdicts
    st.attempts.append(d["architect"]["accepted"] and all(verdicts.get(p, False) for p in st.took_on))


def _step_failed(rs: RunState, d: dict) -> None:
    st = _open_step(rs, d)
    _require(st.neighbour is None, "a step failed after its neighbour was measured")
    if d["reason"] == "took-on-nothing":
        _require(st.took_on is None, "a planned step failed for taking on nothing")
        _require(not d["resisted"], "a step that took on nothing has no resisted findings")
    else:
        _require(st.took_on is not None, f"an unplanned step failed with reason {d['reason']}")
        _require(not st.attempts or not st.attempts[-1], "a step failed after every check passed")
        for fid in d["resisted"]:
            _require(fid in st.took_on, f"{fid} resisted, but the brief doesn't take it on")
    rs.fails += 1
    rs.step = None
    rs.next_step += 1


def _step_judged(rs: RunState, d: dict) -> None:
    st = _open_step(rs, d)
    _require(st.neighbour is not None, "a step judged before its neighbour was measured")
    _require(d["neighbour"] == st.neighbour, "the judged neighbour isn't the one measured")
    _require(_same(d["E_current"], rs.E), f"E_current {d['E_current']} isn't the current state's E {rs.E}")
    _require(_same(d["E_neighbour"], st.neighbour_E), "E_neighbour isn't the neighbour's measured E")
    _require(_same(d["dE"], d["E_neighbour"] - d["E_current"]), "dE isn't E_neighbour − E_current")
    _require(_same(d["T"], st.T), "the judgement's T isn't the step's")
    kept = core.keep(d["dE"], d["T"])
    _require(d["kept"] == kept, f"kept={d['kept']} breaks the keep rule (dE {d['dE']}, T {d['T']})")
    _require(d["uphill"] == (kept and d["dE"] > 0), "uphill must be kept with dE > 0")
    rs.j += 1
    rs.fails = rs.remeasures = 0
    if kept:
        rs.current, rs.E, rs.findings = st.neighbour, st.neighbour_E, st.neighbour_findings
    if kept and rs.E < rs.E_best:
        rs.best, rs.E_best, rs.since_best = rs.current, rs.E, 0
    else:
        rs.since_best += 1
    rs.step = None
    rs.next_step += 1


def _run_ended(rs: RunState, d: dict) -> None:
    _require(rs.current is not None and rs.ended is None, "the run ended twice or before it started")
    _require(rs.step is None, "the run ended inside a step")
    rs.ended = d["reason"]


def _output_chosen(rs: RunState, d: dict) -> None:
    _require(rs.ended is not None and rs.output is None, "an output chosen before the run ended, or twice")
    _require(d["final"]["state"] == rs.current and d["best"]["state"] == rs.best,
             "the output's candidates aren't the final and best states")
    expected = core.choose_output(rs.current, rs.best, rs.output_E["final"], rs.output_E["best"])
    _require(d["output"] == expected, f"the output must be {expected}")
    rs.output = d["output"]


def replay(events: list[dict]) -> RunState:
    rs = RunState()
    for i, ev in enumerate(events, start=1):
        try:
            _validate(ev)
            _require(ev["seq"] == i, f"seq {ev['seq']} where {i} was expected")
            _require(rs.output is None, "an event after the output was chosen")
            d, t = ev["data"], ev["type"]
            if t == "measured":
                _measured(rs, d, ev["state"])
            elif t == "step-started":
                _step_started(rs, d)
            elif t == "step-planned":
                _step_planned(rs, d)
            elif t == "fix-checked":
                _fix_checked(rs, d)
            elif t == "step-failed":
                _step_failed(rs, d)
            elif t == "step-judged":
                _step_judged(rs, d)
            elif t == "for-owner":
                rs.for_owner.append({"seq": ev["seq"], **d})
            elif t == "chronicled":
                rs.journal_length = d["journal_length"]
            elif t == "run-ended":
                _run_ended(rs, d)
            elif t == "output-chosen":
                _output_chosen(rs, d)
            _require(ev["state"] == rs.current,
                     f"state hash {ev['state']} isn't the current state's ({rs.current})")
        except ReplayError as e:
            raise ReplayError(f"event {i} ({ev.get('type')}): {e}") from None
        rs.last_seq = i
    return rs


# --- what next ---------------------------------------------------------------------


def stop(rs: RunState, cfg: dict) -> str | None:
    """The reason the loop stops at its top, or None. Freezing on no new lowest E
    comes first, since the protocol checks it right after judging."""
    if rs.since_best >= cfg["stopping"]["M"]:
        return "frozen-no-new-best"
    if not rs.findings:
        return "empty"
    if core.temperature(rs.j, cfg) <= cfg["schedule"]["T_min"]:
        return "frozen-schedule"
    n = cfg["neighbour"]
    if rs.fails >= n["X"] and rs.remeasures >= n["R"]:
        return "stuck"
    return None


def next_action(rs: RunState, cfg: dict) -> Action:
    if rs.current is None:
        return Action("measure", {"measurement": 0, "purpose": "start"})

    if rs.ended is not None:
        if rs.output is not None:
            return Action("done")
        fe, be, k = rs.output_E["final"], rs.output_E["best"], cfg["output"]["k"]
        if rs.current != rs.best:
            for candidate in sorted(("final", "best"), key=lambda c: (len(rs.output_E[c]), c != "final")):
                if len(rs.output_E[candidate]) < k:
                    return Action("measure", {"measurement": rs.next_measurement, "purpose": "output",
                                              "candidate": candidate})
        return Action("choose-output", {"final": rs.current, "best": rs.best,
                                        "output": core.choose_output(rs.current, rs.best, fe, be)})

    if (st := rs.step) is not None:
        if st.took_on is None:
            return Action("plan", {"step": st.number})
        if st.neighbour is not None:
            return Action("judge", {"step": st.number})
        if st.attempts and st.attempts[-1]:
            return Action("measure", {"measurement": rs.next_measurement, "purpose": "neighbour",
                                      "step": st.number})
        if len(st.attempts) >= cfg["neighbour"]["A"]:
            return Action("fail-step", {"step": st.number, "reason": "attempts",
                                        "resisted": [p for p in st.took_on if not st.last_verdicts.get(p)]})
        return Action("attempt", {"step": st.number, "attempt": len(st.attempts) + 1})

    if reason := stop(rs, cfg):
        return Action("end", {"reason": reason, "T": core.temperature(rs.j, cfg)})
    if rs.fails >= cfg["neighbour"]["X"]:
        return Action("measure", {"measurement": rs.next_measurement, "purpose": "remeasure"})
    return Action("step", {"step": rs.next_step, "j": rs.j, "T": core.temperature(rs.j, cfg)})
