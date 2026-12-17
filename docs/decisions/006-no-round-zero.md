# ADR-006: Drop round 0; S0 is the first best copy

- **Status:** accepted; superseded by [ADR-008](008-plain-threshold-annealing.md)
- **Date:** 2026-12-17
- **Tracking:** `is-7zz.25`
- **Amended by:** [ADR-007](007-findings-last-one-round.md) (points 2 and 5: there's no best copy, so S0 isn't one, and there's no revalidation for the dry run to exercise)
- **Amends:** [ADR-003](003-runs-outside-git-inputs-pinned.md) points 5 and 6 (a run's probe sequence and where its pins are recorded)

## Context

The protocol started every run with round 0: authors modelled the first three probes against S0, the core panel reviewed them, triage ran, and the result became the first benchmark and the first best copy. Round 0 made no moves. Its stated purpose was breadth, since "one example would let the first moves fit a single product."

With S0 holding only the envelope and an empty rule catalog ([ADR-005](005-change-and-decision-anchors.md)), round 0 was doing four jobs, and none of them needs it:

- **A benchmark to measure ΔE on.** A move's ΔE is already taken on the benchmark plus the round's probe, so round 1's moves can be judged on its probe alone.
- **A first best copy.** S0 can be the first best copy. Its energy is the model-wide terms (size, departures, suite failures), and Measure compares only the examples both sides share, so an empty benchmark needs no special case.
- **Examples for round 1's author and reviewers.** The author already handled "no examples for style" in round 0. That moves to round 1.
- **Breadth for the first moves.** An empty model's first gaps are the basics nearly any product exposes: the job it's hired for, what it's made of, where its data flows, who owns what. Round 1's probe is reviewed by the full panel, twelve reviewers, which gives that breadth. What the first moves fit to one product, later probes and the annealing correct.

Round 0 cost three authors and nine core reviewers each reviewing all three probes, about two rounds of review, and produced no move.

## Decision

1. **There's no round 0.** A run starts at round 1 from S0, with an empty benchmark. Round 1 has the full panel, the explorer and up to N moves, like every round.
2. **S0 is the first best copy.** Begin in round 1 copies S0 into both `work/` and `best/`.
3. **The run's pins are recorded in round 1's `draw.json`.** Later rounds check against round 1's.
4. **A run's probe sequence is one probe per round**, up to the max rounds cap, plus spares.
5. **The dry run plays rounds 1 and 2**, so it exercises a round with an empty benchmark and a round with revalidation and a benchmark example. It judges every move at T = 10.
6. **The loop in the protocol starts `best = S0`, and sets and counts `round` explicitly.**

## Options considered

- **Keep round 0.** It spreads the first gap findings across three products before the first move. With an empty S0 those findings are mostly the same basics, and round 0 costs about two rounds of review for that.
- **Round 0 with one probe and no moves.** It keeps a measured baseline but buys nothing round 1's own Measure doesn't. Round 1's Measure compares S0 with itself on an empty benchmark, which is a tie.
- **Round 1 with three probes.** It keeps the breadth and makes moves, but it makes round 1 unlike every other round, for a gain that's small with an empty S0.

## Consequences

- **The first moves fit one product more than before.** They're additive basics, and the next probes either confirm them or file findings against them. Whether early moves overfit shows up in the run's events, such as early structural moves that undo round 1's additions.
- **Rounds are uniform.** Every round brings one probe, the full panel and moves. The protocol loses a special case in Begin, Review, End, Records and Inputs.
- **The first few benchmark examples are thin.** Examples written against a nearly empty model say little, and moves only migrate them mechanically, so they add little to the benchmark's regression check for the rest of the run. Round 0 made this worse, with three thin examples; dropping it doesn't fix it. Re-authoring early examples is a separate decision.
- **Round numbers shift by one.** Anything that refers to round 0, such as `round-000/`, now refers to round 1.
