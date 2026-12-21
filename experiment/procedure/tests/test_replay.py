import pytest

from anneal import core, replay

CFG = {
    "schedule": {"T0": 10, "T_min": 1, "alpha": 0.977},
    "neighbour": {"A": 3, "X": 3, "R": 2},
    "stopping": {"M": 10},
    "output": {"k": 3},
}


def f(id, severity="Major"):
    return {"id": id, "severity": severity}


class Log:
    """Builds an event sequence the way the shell would write it."""

    def __init__(self):
        self.events = []
        self.current = None
        self.measurement = 0
        self.step = 0

    def add(self, type, state, about, **data):
        self.events.append({"seq": len(self.events) + 1, "type": type, "about": about,
                            "state": state, "data": data})
        return self

    def measured(self, purpose, E, findings, candidate=None, state=None):
        n = self.measurement
        self.measurement += 1
        data = {"measurement": n, "purpose": purpose, "E": E, "findings": findings,
                "counts": core.severity_counts(findings)}
        if candidate is not None:
            data["candidate"] = candidate
        return self.add("measured", state or self.current, f"measure-{n:03d}", **data)

    def start(self, E=100, findings=(f("m0-a-1"),), state="h0"):
        self.current = state
        return self.measured("start", E, list(findings), state=state)

    def remeasure(self, E, findings):
        return self.measured("remeasure", E, list(findings))

    def step_started(self, j):
        self.step += 1
        return self.add("step-started", self.current, f"step-{self.step:03d}",
                        step=self.step, j=j, T=core.temperature(j, CFG))

    def planned(self, took_on, refactors=(), loosened=()):
        return self.add("step-planned", self.current, f"step-{self.step:03d}/brief",
                        step=self.step, took_on=list(took_on),
                        refactors=[{"what": w, "reason": "r"} for w in refactors],
                        loosened=[{"what": w, "reason": "r"} for w in loosened])

    def started_and_planned(self, j, took_on):
        self.step_started(j)
        return self.planned(took_on)

    def checked(self, attempt, verdicts, architect=True, took_on=None):
        return self.add("fix-checked", self.current, f"step-{self.step:03d}/attempt-{attempt}",
                        step=self.step, attempt=attempt,
                        took_on=list(took_on if took_on is not None else verdicts),
                        architect={"accepted": architect, "reason": "r"},
                        verdicts=[{"finding": k, "persona": "p", "accepted": v, "reason": "r"}
                                  for k, v in verdicts.items()])

    def failed(self, resisted, reason="attempts"):
        return self.add("step-failed", self.current, f"step-{self.step:03d}",
                        step=self.step, reason=reason, resisted=list(resisted))

    def neighbour(self, hash, E, findings):
        return self.measured("neighbour", E, list(findings), candidate=hash)

    def judged(self, hash, E_current, E_neighbour, T):
        dE = E_neighbour - E_current
        kept = core.keep(dE, T)
        if kept:
            self.current = hash
        return self.add("step-judged", self.current, f"step-{self.step:03d}",
                        step=self.step, E_current=E_current, E_neighbour=E_neighbour, dE=dE, T=T,
                        kept=kept, uphill=kept and dE > 0, neighbour=hash)

    def measured_step(self, j, took_on, hash, E_current, E_neighbour, findings):
        T = core.temperature(j, CFG)
        self.started_and_planned(j, took_on)
        self.checked(1, {p: True for p in took_on})
        self.neighbour(hash, E_neighbour, findings)
        return self.judged(hash, E_current, E_neighbour, T)

    def failed_step(self, j, took_on):
        self.started_and_planned(j, took_on)
        for a in (1, 2, 3):
            self.checked(a, {p: False for p in took_on})
        return self.failed(took_on)

    def ended(self, reason, T):
        return self.add("run-ended", self.current, "events.jsonl", reason=reason, T=T)

    def output_measured(self, candidate, hash, E):
        return self.measured("output", E, [f(f"m{self.measurement}-x-1")], candidate=candidate)

    def output_chosen(self, final, best, output):
        return self.add("output-chosen", self.current, "final", final=final, best=best, output=output)


def run(log):
    return replay.replay(log.events)


# --- happy paths -----------------------------------------------------------------

def test_no_events_is_a_run_that_has_not_started():
    state = replay.replay([])
    assert state.current is None
    assert replay.next_action(state, CFG).kind == "measure"
    assert replay.next_action(state, CFG).detail == {"measurement": 0, "purpose": "start"}


def test_start_sets_the_current_and_best_state():
    state = run(Log().start(E=100, findings=[f("a"), f("b", "Blocker")]))
    assert state.current == "h0"
    assert state.E == 100
    assert [x["id"] for x in state.findings] == ["a", "b"]
    assert (state.best, state.E_best, state.since_best) == ("h0", 100, 0)
    assert state.j == 0 and state.next_measurement == 1 and state.next_step == 1


def test_after_start_the_next_action_is_a_step():
    action = replay.next_action(run(Log().start()), CFG)
    assert action.kind == "step"
    assert action.detail == {"step": 1, "j": 0, "T": 10}


def test_a_kept_downhill_step_moves_the_current_and_best_state():
    log = Log().start(E=100, findings=[f("a"), f("b")])
    log.measured_step(0, ["a"], "h1", 100, 90, [f("c")])
    state = run(log)
    assert (state.current, state.E, state.j) == ("h1", 90, 1)
    assert [x["id"] for x in state.findings] == ["c"]
    assert (state.best, state.E_best, state.since_best) == ("h1", 90, 0)
    assert state.step is None and state.next_step == 2


def test_a_kept_uphill_step_moves_the_current_state_but_not_the_best():
    log = Log().start(E=100)
    log.measured_step(0, ["m0-a-1"], "h1", 100, 107, [f("c")])
    state = run(log)
    assert (state.current, state.E) == ("h1", 107)
    assert (state.best, state.E_best, state.since_best) == ("h0", 100, 1)


def test_a_discarded_step_keeps_the_current_state_and_its_findings():
    log = Log().start(E=100, findings=[f("a")])
    log.measured_step(0, ["a"], "h1", 100, 120, [f("c")])
    state = run(log)
    assert (state.current, state.E, state.j) == ("h0", 100, 1)
    assert [x["id"] for x in state.findings] == ["a"]
    assert state.since_best == 1


def test_a_failed_step_does_not_count():
    log = Log().start(E=100)
    log.failed_step(0, ["m0-a-1"])
    state = run(log)
    assert (state.current, state.j, state.fails, state.since_best) == ("h0", 0, 1, 0)
    assert state.next_step == 2
    assert replay.next_action(state, CFG).detail["j"] == 0


def test_a_measured_step_resets_failures_and_remeasures():
    log = Log().start(E=100)
    for _ in range(3):
        log.failed_step(0, ["m0-a-1"])
    log.remeasure(95, [f("m4-a-1")])
    log.failed_step(0, ["m4-a-1"])
    log.measured_step(0, ["m4-a-1"], "h1", 95, 90, [f("c")])
    state = run(log)
    assert (state.fails, state.remeasures) == (0, 0)


def test_remeasure_replaces_findings_but_not_the_best():
    log = Log().start(E=100)
    for _ in range(3):
        log.failed_step(0, ["m0-a-1"])
    assert replay.next_action(run(log), CFG).kind == "measure"
    assert replay.next_action(run(log), CFG).detail == {"measurement": 1, "purpose": "remeasure"}
    log.remeasure(80, [f("m1-a-1")])
    state = run(log)
    assert (state.current, state.E, state.fails, state.remeasures) == ("h0", 80, 0, 1)
    assert [x["id"] for x in state.findings] == ["m1-a-1"]
    assert state.E_best == 100


def test_escalation_fails_the_step_early():
    log = Log().start(E=100)
    log.started_and_planned(0, ["m0-a-1"])
    log.failed(["m0-a-1"], reason="escalated")
    log.add("for-owner", "h0", "step-001", source="fixer", finding="m0-a-1", request="needs INV-1 change")
    state = run(log)
    assert state.fails == 1
    assert state.for_owner == [{"seq": 5, "source": "fixer", "finding": "m0-a-1",
                                "request": "needs INV-1 change"}]


def test_chronicled_records_the_journal_length():
    log = Log().start().add("chronicled", "h0", "calls/c1", call="c1", journal_length=420, summary=False)
    assert run(log).journal_length == 420


# --- next_action inside a step ---------------------------------------------------

def test_next_action_within_a_step():
    log = Log().start(E=100, findings=[f("a"), f("b")])
    log.step_started(0)
    assert replay.next_action(run(log), CFG).kind == "plan"
    assert replay.next_action(run(log), CFG).detail == {"step": 1}
    log.planned(["a", "b"])
    assert replay.next_action(run(log), CFG).kind == "attempt"
    assert replay.next_action(run(log), CFG).detail == {"step": 1, "attempt": 1}
    log.checked(1, {"a": True, "b": False})
    assert replay.next_action(run(log), CFG).detail == {"step": 1, "attempt": 2}
    log.checked(2, {"a": True, "b": True})
    action = replay.next_action(run(log), CFG)
    assert action.kind == "measure"
    assert action.detail == {"measurement": 1, "purpose": "neighbour", "step": 1}
    log.neighbour("h1", 90, [f("c")])
    assert replay.next_action(run(log), CFG).kind == "judge"


def test_next_action_fails_the_step_after_A_rejected_attempts():
    log = Log().start()
    log.started_and_planned(0, ["m0-a-1"])
    for a in (1, 2, 3):
        log.checked(a, {"m0-a-1": False})
    action = replay.next_action(run(log), CFG)
    assert action.kind == "fail-step"
    assert action.detail == {"step": 1, "reason": "attempts", "resisted": ["m0-a-1"]}


# --- stopping ----------------------------------------------------------------------

def test_stop_empty_when_the_current_state_has_no_findings():
    state = run(Log().start(findings=[]))
    assert replay.stop(state, CFG) == "empty"
    assert replay.next_action(state, CFG).kind == "end"
    assert replay.next_action(state, CFG).detail == {"reason": "empty", "T": 10}


def test_stop_frozen_by_the_schedule():
    log = Log().start(E=1000)
    E = 1000
    for j in range(99):
        log.measured_step(j, ["m0-a-1"], f"h{j + 1}", E, E - 1, [f("m0-a-1")])
        E -= 1
    state = run(log)
    assert state.j == 99
    assert replay.stop(state, CFG) == "frozen-schedule"


def test_no_stop_one_step_before_the_schedule_runs_out():
    log = Log().start(E=1000)
    E = 1000
    for j in range(98):
        log.measured_step(j, ["m0-a-1"], f"h{j + 1}", E, E - 1, [f("m0-a-1")])
        E -= 1
    assert replay.stop(run(log), CFG) is None


def test_stop_frozen_with_no_new_lowest_E_after_M_measured_steps():
    log = Log().start(E=100)
    for j in range(10):
        log.measured_step(j, ["m0-a-1"], f"h{j + 1}", 100, 100, [f("m0-a-1")])  # kept, never lower
    state = run(log)
    assert state.since_best == 10
    assert replay.stop(state, CFG) == "frozen-no-new-best"


def test_failed_steps_neither_count_toward_nor_reset_freezing():
    log = Log().start(E=100)
    for j in range(9):
        log.measured_step(j, ["m0-a-1"], f"h{j + 1}", 100, 130, [f("x")])  # discarded
    log.failed_step(9, ["m0-a-1"])
    state = run(log)
    assert state.since_best == 9
    assert replay.stop(state, CFG) is None


def test_stop_stuck_after_R_remeasures_each_followed_by_X_failures():
    log = Log().start(E=100)
    for _ in range(2):
        for _ in range(3):
            log.failed_step(0, ["m0-a-1"])
        log.remeasure(100, [f("m0-a-1")])
    assert replay.stop(run(log), CFG) is None
    for _ in range(3):
        log.failed_step(0, ["m0-a-1"])
    state = run(log)
    assert (state.fails, state.remeasures) == (3, 2)
    assert replay.stop(state, CFG) == "stuck"


def test_a_new_lowest_E_takes_precedence_over_an_empty_state():
    # The protocol checks freezing after judging, before the loop sees an empty F(s).
    log = Log().start(E=100)
    for j in range(9):
        log.measured_step(j, ["m0-a-1"], f"h{j + 1}", 100, 100, [f("m0-a-1")])
    log.measured_step(9, ["m0-a-1"], "h10", 100, 100, [])
    assert replay.stop(run(log), CFG) == "frozen-no-new-best"


# --- output ----------------------------------------------------------------------

def ended_log(final_differs=True):
    log = Log().start(E=100)
    log.measured_step(0, ["m0-a-1"], "h1", 100, 90, [f("x")])
    if final_differs:
        log.measured_step(1, ["x"], "h2", 90, 95, [])
    else:
        log.measured_step(1, ["x"], "h2", 90, 80, [])
    log.ended("empty", core.temperature(2, CFG))
    return log


def test_run_ended_records_the_reason():
    state = run(ended_log())
    assert state.ended == "empty"


def test_output_measurements_alternate_until_k_each():
    log = ended_log()
    assert replay.next_action(run(log), CFG).detail == {"measurement": 3, "purpose": "output", "candidate": "final"}
    log.output_measured("final", "h2", 95)
    assert replay.next_action(run(log), CFG).detail["candidate"] == "best"
    for c, E in [("best", 91), ("final", 96), ("best", 89), ("final", 94), ("best", 90)]:
        log.output_measured(c, None, E)
    state = run(log)
    assert state.output_E == {"final": [95, 96, 94], "best": [91, 89, 90]}
    action = replay.next_action(state, CFG)
    assert action.kind == "choose-output"
    assert action.detail == {"final": "h2", "best": "h1", "output": "best"}


def test_output_is_chosen_at_once_when_final_is_best():
    action = replay.next_action(run(ended_log(final_differs=False)), CFG)
    assert action.kind == "choose-output"
    assert action.detail == {"final": "h2", "best": "h2", "output": "final"}


def test_done_after_the_output_is_chosen():
    log = ended_log(final_differs=False)
    log.output_chosen({"state": "h2", "E": [], "mean": None}, {"state": "h2", "E": [], "mean": None}, "final")
    state = run(log)
    assert state.output == "final"
    assert replay.next_action(state, CFG).kind == "done"


# --- protocol violations ---------------------------------------------------------

def broken(log, mutate):
    mutate(log.events)
    with pytest.raises(replay.ReplayError):
        replay.replay(log.events)


def test_rejects_a_gap_in_seq():
    broken(Log().start().add("chronicled", "h0", "c", call="c", journal_length=1, summary=False),
           lambda ev: ev[1].update(seq=3))


def test_rejects_an_unknown_event_type():
    broken(Log().start(), lambda ev: ev[0].update(type="moved"))


def test_rejects_an_event_that_does_not_match_its_schema():
    broken(Log().start(), lambda ev: ev[0]["data"].pop("E"))


def test_rejects_a_step_before_the_start_measurement():
    log = Log()
    log.current = "h0"
    log.started_and_planned(0, ["a"])
    with pytest.raises(replay.ReplayError):
        run(log)


def test_rejects_a_second_start():
    log = Log().start()
    log.start()
    with pytest.raises(replay.ReplayError):
        run(log)


def test_rejects_a_step_with_the_wrong_j():
    log = Log().start()
    log.started_and_planned(4, ["m0-a-1"])
    with pytest.raises(replay.ReplayError, match="j"):
        run(log)


def test_rejects_taking_on_a_finding_the_state_does_not_have():
    log = Log().start(findings=[f("a")])
    log.started_and_planned(0, ["zzz"])
    with pytest.raises(replay.ReplayError, match="zzz"):
        run(log)


def test_rejects_a_neighbour_measured_before_its_fix_was_accepted():
    log = Log().start()
    log.started_and_planned(0, ["m0-a-1"])
    log.checked(1, {"m0-a-1": False})
    log.neighbour("h1", 90, [])
    with pytest.raises(replay.ReplayError):
        run(log)


def test_rejects_a_judgement_that_breaks_the_keep_rule():
    log = Log().start(E=100)
    log.started_and_planned(0, ["m0-a-1"])
    log.checked(1, {"m0-a-1": True})
    log.neighbour("h1", 150, [])
    log.add("step-judged", "h1", "step-001", step=1, E_current=100, E_neighbour=150, dE=50, T=10,
            kept=True, uphill=True, neighbour="h1")
    with pytest.raises(replay.ReplayError, match="keep"):
        run(log)


def test_rejects_a_judgement_whose_energies_disagree_with_the_records():
    log = Log().start(E=100)
    log.started_and_planned(0, ["m0-a-1"])
    log.checked(1, {"m0-a-1": True})
    log.neighbour("h1", 90, [])
    log.judged("h1", 95, 90, 10)
    with pytest.raises(replay.ReplayError):
        run(log)


def test_rejects_an_event_whose_state_hash_is_wrong():
    log = Log().start()
    log.add("chronicled", "elsewhere", "c", call="c", journal_length=1, summary=False)
    with pytest.raises(replay.ReplayError, match="hash"):
        run(log)


def test_rejects_a_step_after_the_run_ended():
    log = ended_log()
    log.started_and_planned(2, ["x"])
    with pytest.raises(replay.ReplayError):
        run(log)


def test_rejects_an_attempt_out_of_order():
    log = Log().start()
    log.started_and_planned(0, ["m0-a-1"])
    log.checked(2, {"m0-a-1": True})
    with pytest.raises(replay.ReplayError, match="attempt"):
        run(log)


# --- the architect's brief (ADR-012) ---------------------------------------------

def test_a_step_that_takes_on_nothing_fails_and_counts_toward_X():
    log = Log().start(E=100)
    log.step_started(0)
    log.failed([], reason="took-on-nothing")
    state = run(log)
    assert (state.j, state.fails, state.next_step, state.step) == (0, 1, 2, None)
    assert replay.next_action(state, CFG).detail == {"step": 2, "j": 0, "T": 10}


def test_X_steps_that_take_on_nothing_lead_to_a_remeasure():
    log = Log().start(E=100)
    for _ in range(3):
        log.step_started(0)
        log.failed([], reason="took-on-nothing")
    assert replay.next_action(run(log), CFG).detail == {"measurement": 1, "purpose": "remeasure"}


def test_an_interrupted_step_keeps_its_brief_once_planned():
    log = Log().start(findings=[f("a"), f("b")])
    log.started_and_planned(0, ["a"])
    state = run(log)
    assert state.step.took_on == ["a"]
    assert replay.next_action(state, CFG).detail == {"step": 1, "attempt": 1}


def test_the_architect_can_reject_an_attempt_every_checker_accepted():
    log = Log().start(findings=[f("a")])
    log.started_and_planned(0, ["a"])
    log.checked(1, {"a": True}, architect=False)
    assert replay.next_action(run(log), CFG).detail == {"step": 1, "attempt": 2}


def test_a_revised_brief_may_drop_a_finding():
    log = Log().start(findings=[f("a"), f("b")])
    log.started_and_planned(0, ["a", "b"])
    log.checked(1, {"a": True, "b": False})
    log.checked(2, {"a": True})
    state = run(log)
    assert state.step.took_on == ["a"]
    assert replay.next_action(state, CFG).kind == "measure"


def test_rejects_a_revised_brief_that_takes_on_a_new_finding():
    log = Log().start(findings=[f("a"), f("b")])
    log.started_and_planned(0, ["a"])
    log.checked(1, {"a": False})
    log.checked(2, {"a": True, "b": True})
    with pytest.raises(replay.ReplayError, match="didn't"):
        run(log)


def test_rejects_a_verdict_on_a_finding_the_attempt_does_not_take_on():
    log = Log().start(findings=[f("a"), f("b")])
    log.started_and_planned(0, ["a", "b"])
    log.checked(1, {"a": True, "b": True}, took_on=["a"])
    with pytest.raises(replay.ReplayError, match="verdict"):
        run(log)


def test_rejects_planning_a_step_twice():
    log = Log().start(findings=[f("a")])
    log.started_and_planned(0, ["a"])
    log.planned(["a"])
    with pytest.raises(replay.ReplayError, match="twice"):
        run(log)


def test_rejects_a_plan_outside_a_step():
    log = Log().start(findings=[f("a")])
    log.step += 1
    log.planned(["a"])
    with pytest.raises(replay.ReplayError):
        run(log)


def test_rejects_a_plan_that_takes_on_nothing():
    log = Log().start(findings=[f("a")])
    log.step_started(0)
    log.planned([])
    with pytest.raises(replay.ReplayError):
        run(log)


def test_rejects_an_attempt_before_the_step_was_planned():
    log = Log().start(findings=[f("a")])
    log.step_started(0)
    log.checked(1, {"a": True})
    with pytest.raises(replay.ReplayError, match="planned"):
        run(log)


def test_rejects_taking_on_nothing_after_the_step_was_planned():
    log = Log().start(findings=[f("a")])
    log.started_and_planned(0, ["a"])
    log.failed([], reason="took-on-nothing")
    with pytest.raises(replay.ReplayError, match="nothing"):
        run(log)


def test_rejects_running_out_of_attempts_before_the_step_was_planned():
    log = Log().start(findings=[f("a")])
    log.step_started(0)
    log.failed(["a"], reason="attempts")
    with pytest.raises(replay.ReplayError, match="unplanned"):
        run(log)


def test_rejects_a_resisted_finding_the_brief_does_not_take_on():
    log = Log().start(findings=[f("a"), f("b")])
    log.started_and_planned(0, ["a"])
    log.checked(1, {"a": False})
    log.failed(["b"])
    with pytest.raises(replay.ReplayError, match="resisted"):
        run(log)


def test_the_architect_can_escalate_to_the_owner():
    log = Log().start()
    log.add("for-owner", "h0", "step-001/brief", source="architect", finding="m0-a-1", request="needs INV-2 change")
    assert run(log).for_owner[0]["source"] == "architect"
