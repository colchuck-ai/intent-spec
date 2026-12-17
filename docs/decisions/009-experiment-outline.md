# ADR-009: The model is the goal; the experiment tests whether it's worth using, and follows the classic outline

- **Status:** accepted (2026-12-17, owner)
- **Date:** 2026-12-17
- **Tracking:** `is-7zz.31`
- **Amends:** [ADR-008](008-plain-threshold-annealing.md) point 9 (evaluation is designed before the runs, not once the search works) and its use of "the experiment" for the build. ADR-001 and ADR-002 also call the build "the experiment"; they're left as written, and this record says how to read them.

## Context

The documents treated building the model as the experiment. The protocol's question was "can an agent-run search build one unified model?", with "is it useful?" as a second half left to a separate evaluation document, to be designed once the search worked.

That framing was wrong in two ways. First, building a unified model isn't in question: annealing ends on some model by construction, and its own measure, the panel's findings, only says the panel is satisfied. Second, putting the usefulness test after the build undermined it. The answer keys must be written before any model exists, the win criteria must be fixed before any run ends, and the products the test needs must be reserved before `anneal prepare` pins the build's pool. So the test's design has to come first.

The owner wants the repository's goal to be the model, with an experiment embedded in it to show the model is worth using, and wants that experiment written up in the classic outline: title, question, hypothesis, materials, procedure, results, conclusion.

## Decision

1. **The root README is about the model only.** It links to the experiment.
2. **The experiment has one document, `experiment/experiment.md`, in the outline.** Its question is whether the model helps; its hypothesis is that agents understand and build from a product they haven't seen better with the model than with the product's sources alone or the anchors used separately, with the reason, and the prediction that the gain is largest on cross-discipline tasks.
3. **The hypothesis is about agents.** People aren't tested.
4. **Building the model is step 1 of the procedure**, set out in `experiment/procedure/build-protocol.md`. It tests nothing, and nothing it measures is evidence for the hypothesis. Its run's chosen state is called its *output*, so the outline's *results* means only the experiment's.
5. **The rest of the procedure is in `experiment/procedure/experiment-protocol.md`**: the reserved products, tasks, answer keys, conditions, trials, scoring, analysis plan and the choice of the model to ship. It must be complete and approved before the first build run.
6. **Two reserved sets.** `anneal prepare` reserves a test set, on which the hypothesis is tested, and a selection set, on which the model to ship is chosen, so choosing the best run doesn't inflate the scores the hypothesis is judged on. Their sizes come from the analysis plan's power estimate.
7. **Held-out energy (E_test) is dropped.** It's the panel's opinion, so it can't test the hypothesis, and every measurement in a build already draws fresh products.
8. **The layout follows the outline.** The model lives at the root (`model/`, `tests/`, `reference/`, `Makefile`). `experiment/` holds `experiment.md`, `materials/` (anchor readings, products, skills, tasks, answer keys, config), `procedure/` (the two protocols and `anneal`) and `results/`.
9. **The v1 code is deleted.** `anneal.py`, its tests, `pyproject.toml`, `uv.lock`, `prompt.md` and `personas/` didn't run against v2 and are preserved under the tag `archive/erd-model`.

## Options considered

- **Keep the build as the experiment, with evaluation as a second phase.** Rejected: it asks a question whose answer is known, and it schedules the real test too late to be fair.
- **Make the root README the experiment write-up.** Rejected: the repository's goal is the model, and someone who wants the spec shouldn't have to read an experiment to find it.
- **Test the hypothesis on people too.** Deferred: it costs far more, and the agent result comes first.
- **One reserved set for both testing and choosing.** Rejected: picking the best of K runs on the products it's then scored on inflates the score.

## Consequences

- The experiment's design (analysis plan, power estimate, task suite, answer keys, judge) moves ahead of the build's first run.
- The beads epic `is-7zz` splits into two: build the model, and test the model.
- Paths in ADR-001 to ADR-003 (`anchors/`, `experiment/data/`, `experiment/runs/`, `experiment/skills/`) predate the move; the current paths are under `experiment/materials/`, `experiment/results/` and `experiment/procedure/`.
