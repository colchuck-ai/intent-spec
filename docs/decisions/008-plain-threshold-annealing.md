# ADR-008: Plain threshold annealing: a full measurement per neighbour, anchors only through personas, evaluation split out

- **Status:** accepted (2026-12-17, owner)
- **Date:** 2026-12-17
- **Tracking:** `is-7zz.28`
- **Supersedes:** [ADR-005](005-change-and-decision-anchors.md) (except the two anchors, PEP 1 and MADR, and the change-steward persona, which stand), [ADR-006](006-no-round-zero.md), [ADR-007](007-findings-last-one-round.md) (except point 5, which stands as amended in point 10: there's no best copy, but the result is chosen between the final state and the lowest-E state)
- **Amends:** INV-10, *every change earns its place* (departures are no longer declared or counted; see Consequences), and the weight sweep of 2026-12-16, which is dropped

## Context

Protocol v2 had grown to about 560 lines. Most of it managed the gap between the textbook loop and what a run did:

- **Rounds** grouped up to N moves under one review, and a move's ΔE was *estimated* by critics instead of measured. That needed rules for critic scope, critic findings that counted in only one ΔE, moot and waiting moves, and move ordering.
- **Departures** were a second channel for anchor fidelity, beside findings. That needed `departures.yaml`, citation-counting rules, a diff check, the critic checking citations, a 50-point weight, and a weight sweep to study that weight.
- **Triage, the explorer and the routing exercise** each added an agent role, its bundle and its rules.
- **The held-out task evals** lived in the protocol, though nothing in a run depends on them.

The owner wants the experiment to read as simulated annealing, and to start with as little setup as possible. Assumptions about what the model should contain belong in the reviewers, who stand in for the people who will use it, not in seeds or extra mechanisms.

## Decision

1. **The loop is the textbook loop with threshold accepting.** The run starts at S0 and measures it. Each step makes one neighbour, measures it, and keeps it when E(s') − E(s) ≤ T. A kept neighbour's findings replace the current ones.
2. **Measure is the full panel, every time.** A measurement draws m products (3 to 5) at random from the pool, spread across tags. One author agent per product writes that product up under the state, seeing only the model and its own product. The fixed panel reviews the model together with all the write-ups, and E is the weighted findings plus a small size term. Each measurement stands alone. Its noise is accepted, and m is chosen by the dry run to keep it small. The current state isn't re-measured.
3. **A neighbour fixes up to n findings drawn from the current state's.** The draw is random, without replacement, weighted by severity. n falls with T, from n₀ at T₀ to 1, so hot steps make big jumps and cold steps make small refinements. A rejected neighbour leaves the current findings in place for the next draw.
4. **Fixes are checked by the persona that filed them.** The fixer and the filing personas loop for up to A attempts. If any picked finding still isn't accepted, the step fails: the neighbour is discarded with a notice, and the step doesn't count. Agent calls aren't what limits a run.
5. **No budget limits a run; the schedule bounds it, and the run ends when it freezes.** There's no cap on agent calls or spend, and products are drawn at random and can be drawn again, so nothing runs out. T falls by a fixed factor α at every measured step. The run freezes when T reaches T_min (the schedule has run out), or when M measured steps in a row pass without a new lowest E (the lowest any kept state has been measured at). It also ends when the current state has no findings to pick. Counting discards in a row isn't enough, since near T_min a neutral neighbour is often kept on noise alone and each keep would restart the count. (Amended 2026-12-17 by owner decision: both freeze conditions replace "M measured steps in a row discarded", and T no longer stays at T_min.) Failed steps neither count toward freezing nor reset the count. Instead there's a retry inside a retry: after X failed steps in a row, the current state is measured again, and fresh findings replace the old ones. After R re-measurements in a row with no successful fix, the run ends as stuck.
6. **Anchors enter only through the personas.** Each persona's skill carries its anchor items and argues for them through findings and their severity. There are no departures, no departure weight, no citation counting and no weight sweep. S0 is the envelope and an empty rule catalog.
7. **The panel is fixed.** All fourteen personas review every measurement, so every anchor has an advocate every time and measurements are comparable. There's no specialist rotation.
8. **Cut:** rounds and the per-round move cap, critics and estimated ΔE, triage, the explorer, the routing exercise, test failures as an energy term (authors still run `make test` on their write-ups, and the panel sees the output), and the second research question about weights.
9. **Evaluation moves to `experiment/procedure/experiment-protocol.md`.** The protocol only reserves the held-out products before the runs. E_test and the task evals are designed once the search works.
10. **The result is the better of two candidates, re-measured.** (Added 2026-12-17 by owner decision, amending ADR-007 point 5.) When a run stops, the state it ended on and the kept state with the lowest E are each measured k more times on fresh draws, and the lower mean is the run's result in `final/`. Neither is copied during the run; both are rebuilt from the kept patches. Picking the lowest E alone would pick a lucky draw (the winner's curse), and the final state alone can sit above the best one, since near T_min neutral neighbours are kept on noise.

## Options considered

- **Keep rounds with estimated ΔE (v2).** One review served N moves, which is cheap per move, but ΔE was a critic's estimate, not a measurement, and most of the protocol's machinery existed to manage that gap.
- **Measure current and neighbour on the same products every step.** This gives an apples-to-apples ΔE at twice the cost per step, and the current state's findings would be refreshed every step. Rejected for simplicity. If the dry run shows measurement noise swamping ΔE, revisit it.
- **Pick findings by severity order, or let the fixer choose.** Severity order keeps hitting the same findings after a reject. The fixer choosing puts a judgment in the neighbour function that the script can't replay.
- **Keep departures beside findings.** It's a direct check on anchor fidelity, but it's a second channel the personas already cover. A persona whose framework the model has bent files a finding against it.

## Consequences

- **Every step is honest.** ΔE is the difference of two measurements, not an estimate, so the keep rule judges what the panel actually sees.
- **A lucky measurement is sticky.** The current state's E is re-measured only after repeated failed fixes, so a state kept on an easy draw is harder to beat, and the search may freeze early. Setting m and T_min from the measured noise limits this. If it's still a problem, re-measuring the current state is the fix.
- **A step costs a full panel review.** That's m authors and fourteen reviewers, plus the fixer and the checkers. There's no spending cap, so a run's cost isn't known in advance, but α, T₀ and T_min cap its measured steps (99 with the starting values), and the stuck rule bounds its failed steps.
- **Every eligible product is pinned.** A run has no fixed length, so `anneal prepare` fetches the whole eligible pool (about 730 products before size caps), not a pre-drawn sequence. Each run draws from it with its own seed.
- **Unfixable findings get a second chance, then end the run.** A failed fix may mean the findings were unfixable, not the state. Re-measuring gives fresh findings on fresh products, and it also replaces a lucky E. A state that still can't be improved after R re-measurements ends the run as stuck, so no run loops forever.
- **Anchor fidelity rests on the personas.** Nothing counts departures mechanically. Calibration has to show each persona notices when its framework is misrepresented. Anchor fidelity can still be reported after a run, in evaluation.
- **INV-10 changes.** "Every addition is justified by an example that needs it" stands, enforced by simplicity-advocate's `excess` findings. "Departing from an anchor... is declared with its reason and weighted heavily" no longer describes any mechanism. The departure clause is replaced by: a departure from an anchor is caught by that anchor's persona and weighed like any other finding.
- **Change and decision records** are still earned like any concept. Change-steward reviews against PEP 1 and MADR every measurement, but there's no routing exercise or test change.
- **The protocol is much shorter**, and every agent role maps to one part of the loop: author and reviewer to measure, fixer and checker to the neighbour, chronicler to the journal.
