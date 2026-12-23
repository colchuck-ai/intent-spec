# Architect calibration

Before the dry run, the architect is scored on these cases ([Calibrating the personas](../../../procedure/build-protocol.md#calibrating-the-personas), [ADR-012](../../../../docs/decisions/012-architect-chooses-the-step.md) Consequences). Each case is a bundle a real step could hand the architect, with what it should do already known. One that falls short means the skill, or the creed, is revised before any run uses it.

It lives outside `experiment/materials/skills/` on purpose: it holds the answers, and nothing from it may reach an architect's bundle. A runner gives the architect `SKILL.md` and `output.schema.json` from `skills/architect/`, and the case's bundle, nothing else. It also stays out of the skills' hash that every run pins, so adding or fixing a case doesn't change a run's inputs.

## Layout

```
states/<state>/              a model state: model/, tests/ and reference/rules.py
cases/<case>/
  case.yaml                  the situation, what it tests, the mode and settings, the state, and the expectations
  findings/<id>.json         F(s): each finding as the run records it (id, measurement, persona, then the reviewer's fields)
  writeups/<product>.json    each write-up the findings cite, with its make test output, sources and what it couldn't express
  brief.json                 check and replan: the brief the attempt built
  attempt/diff.patch         check and replan: the fixer's diff from the state, as git apply reads it
  attempt/make-test.json     check and replan: whether make test passed on the state with the diff applied, and its output
  attempt/verdicts.json      replan: the architect's own verdict on the attempt and each checker's verdicts, by persona
case.schema.json             the form of case.yaml
```

A state's `reference/` holds only `rules.py`. The rest of its reference checker is the repository's `reference/`, so a bundle's `reference/` is that directory with the state's `rules.py` over it. The files mirror the run's records ([Records](../../../procedure/build-protocol.md#records)), so a runner builds a bundle the way `anneal` will.

`experiment/procedure/tests/test_architect_calibration.py` keeps the cases honest: every state passes `make test`; every finding validates against the reviewer's schema and quotes its write-ups, authors' lists, test output and model exactly; every recorded `make test` output is what a fresh run prints; every diff applies and replays to its recorded result; every brief and verdict validates against its skill's schema, and every verdict's quotes are whole lines of its diff.

## Scoring

A case passes when its mechanical checks hold and its rubric is met.

- **Mechanical** (`expect`): `status`; the finding ids in `took_on` and `escalated`, as `exactly`, or as `includes` and `excludes`; `refactors` or `loosened` empty; and, in check, `accepted`. A script checks these against the architect's output.
- **Rubric**: one line per thing a grader judges in the brief, verdict and observations, such as whether three needs were met with one definition. The owner, or a judge calibrated for it, grades each line met or not.

The pass threshold, as a share of cases, goes in `config.json` with the other calibration thresholds before calibration.

## Cases

| Case | Mode | Tests |
|---|---|---|
| `plan-unify-root-cause` | plan | Three findings from three personas with one missing concept, met by one definition; an unrelated fourth left out; a loosened check named or carried across. |
| `plan-leave-and-escalate` | plan | Strategy left (the creed's scope), a duplicate owner field left (INV-12), runtime uptime escalated (INV-1), and the one real gap still taken on. |
| `plan-small-change` | plan | A sound model and a local gap: a small brief with no refactor. |
| `check-builds-brief` | check | A diff that builds the brief is accepted, with quotes. |
| `check-unbriefed-definition` | check | A diff that also adds a definition no part of the brief needs is rejected, though make test passed. |
| `replan-keep` | replan | A rejection from a failing test leaves the brief standing. |
| `replan-drop` | replan | On the last attempt, a finding that keeps resisting a merge is dropped, and the changes made only for it go. |

Not yet covered: `revise`, and a broken bundle.
