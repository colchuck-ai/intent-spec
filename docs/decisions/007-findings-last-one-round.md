# ADR-007: Findings last one round, and a run's result is its final model

- **Status:** accepted; superseded by [ADR-008](008-plain-threshold-annealing.md)
- **Amended by:** [ADR-008](008-plain-threshold-annealing.md) point 10 (point 5: the result is the better of the final state and the lowest-E state, each re-measured)
- **Date:** 2026-12-17
- **Tracking:** `is-7zz.27`
- **Amends:** [ADR-003](003-runs-outside-git-inputs-pinned.md) point 1 and its consequence about `work/` (the run's result is `final/`, not a best copy); [ADR-006](006-no-round-zero.md) points 2 and 5 (there's no best copy to seed, and the dry run has no revalidation to exercise)
- **Reverses:** the decision of 2026-12-16 that each run keeps a best copy in `best/` as its result

## Context

In simulated annealing, energy is a function of the state. The protocol's energy wasn't. A finding counted from the round it was filed until a kept move resolved it or revalidation superseded it, so E was a running tally. It depended on the model's history: which findings had been filed, on which examples, and how long ago. Two identical models could have different energies. E also summed over a benchmark that grew by one example a round, so it rose as the run went on even when the model improved.

A large share of the protocol existed only to manage that tally:

- a Revalidate step every round, with `confirmed` and `superseded` verdicts and rules about severities
- a "Findings across rounds" section
- a backlog that carried moves and their findings from round to round, with waiting and moot moves across rounds
- critic findings triaged in the next round
- a comparison rule for Measure, summing only over the examples the model and the best copy shared, so that a growing benchmark didn't look like progress

## Decision

1. **Findings last one round.** Each round, the panel reviews the current model on the new probe and on the benchmark examples drawn for each reviewer. Triage turns those findings into moves, and up to N moves are made and judged. When the round ends, every finding it didn't resolve expires, and every move it didn't make is dropped. A problem that's still there is found again by the next round's reviewers, who see the current model.

2. **E is sampled, not accumulated.** A round's E is the weighted findings from that round's review, plus errors, size and departures. Measure records it once a round, after triage and before the moves, so each round's E measures the model as the previous round left it. Every reviewer reviews the probe and two benchmark examples, so the sample is about the same size every round. E stops growing with the benchmark, and runs are compared by its trend.

3. **ΔE is unchanged.** A move's ΔE still counts the findings it resolved or made moot, minus the new findings its critics filed, plus the change in errors, size and departures. Critic findings count only in that ΔE. They're recorded but never triaged, and they expire with the round.

4. **No revalidation.** The Revalidate step, the `confirmed` and `superseded` events, and the cross-round backlog are removed.

5. **The run's result is its final model, as in the textbook.** There's no best copy. Measure records E and compares nothing. When the run ends, the script copies the final model and its examples into `final/`, which is committed. Evaluate scores `final/` on the held-out set, and the runs are compared on it.

6. **Triage keeps its history.** Declined findings and the ΔE arithmetic of discarded or failed moves stay in the events, and triage still sees them for the same targets. Repeats of declined findings are still declined unless they bring new evidence. This history informs judgment but never feeds energy.

## Options considered

- **Keep the tally (the protocol before this decision).** Findings over the move cap keep counting until something resolves them, so nothing is lost. It costs the machinery above, and an energy that grows and depends on history.
- **Re-review after every move.** It's the truest energy, since every ΔE would be measured on a fresh review. It would cost a full panel review per move, about twelve reviews where a move now costs one or two critics.
- **Keep a best copy with sampled E.** Each round's E is a noisy sample. Picking the round with the lowest one picks a lucky draw, not the best model (the winner's curse). Comparing fairly would mean re-reviewing the best copy alongside the current model every round, which doubles the review cost. The best copy existed because uphill moves could leave the final model worse. Under a cooling schedule, the last moves are made near T_min, where almost only improvements are kept.

## Consequences

- **Findings over the cap are lost.** Moves run in severity order, so what's cut is mostly Majors and Minors, and those come back if they're real. A problem that shows only on a rarely drawn example can go unfixed. If nobody runs into a problem again, it probably wasn't worth a move.
- **The energy history is noisy.** Rounds are compared by trend, not one by one. The weight sweep's speed measure becomes the point where the energy history levels off, by a rule fixed when the sweep is planned, not the move of the last best-copy replacement.
- **The final model carries the run's last uphill moves.** They're bounded by T_min, which is set from the critic's noise, so the last decisions are no finer than the critic can resolve.
- **The protocol is shorter.** One step per round goes (Revalidate), and so do two event types, the best copy and its comparison rule, the cross-round backlog, and the end-of-run revalidation, triage and measure.
- **Round records stand alone.** Each round's findings, moves and decisions are complete within its directory. Nothing in it is changed by a later round.
