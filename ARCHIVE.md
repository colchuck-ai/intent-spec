# Archive

Earlier attempts are kept as git tags, not on `main`. Treat them as reference material: read them, don't build on them.

| Tag | What it holds |
|---|---|
| `archive/erd-model` | v1: an ERD-based model annealed over two rounds. |
| `archive/anneal-v2` | v2: threshold annealing from an empty model with a 14-persona review panel, the `anneal` program (nono-sandboxed agent calls), the 14 anchor readings, the reference checker, ADR-001 to ADR-012 and the experiment design (tasks, analysis plan, power estimate). |

Browse one with `git show archive/anneal-v2:README.md`, or check it out beside `main` with `git worktree add ../intent-spec-v2 archive/anneal-v2`.

All v2 beads were closed on 2026-12-25 with the label `archived-v2` (`bd list --all --label archived-v2`).

What v3 copied from v2 (the anchor readings, the product snapshot, the tasks and the kept invariants), and what it reads only as reference, is recorded in [ADR-003](docs/decisions/003-what-carries-over-from-v2.md).

## v2 decisions recorded as beads memories

These were the `bd remember` entries when v2 was archived. They describe v2's design, not the current one.

### analysis-plan-decided-2026-12-17

Analysis plan (owner, 2026-12-17): delta=0.10 on a 0-1 task score; every one of the K=3 arms must beat BOTH Anchors and Sources (one-sided paired t on product-level diffs, alpha 0.05 each, intersection-union, no correction); 12 tasks/product (half understanding, half building; half cross-discipline), 2 trials; a pilot on 4 build-pool products sets the test set at 20-40 (power.py, target 0.80, noise = max(assumed, pilot)); selection set 8; LLM drafts keys, owner audits a sample.

### anchors-v2-decided-2026-12-15-eleven-odi

Anchors: fourteen (ODI, C4, DFD3, STRIDE, NIST SP 800-30r1, LINDDUN, HCGF, OSCAL, OpenSLO, NIST SP 800-34r1, RACI, PEP 1, KEP, MADR 4.0.0). KEP added by ADR-010 (2026-12-19), read by change-steward only (no new persona): readiness before implementable, links to the product intent a change adds/changes/removes/relies on, status, relations between changes; expressiveness not a gate; relations only, no schedule. As of ADR-008 anchors enter the search ONLY through persona skills: no departures, citation counting or departure weight. Panel is fixed: all 14 personas every measurement, no specialist rotation.

### architect-adr-012-2026-12-21

ADR-012 (accepted 2026-12-21, owner): no random pick; picks(T) and n0 gone. Architect role sees model + all F(s) (+ failed-step records since last measurement), chooses findings, writes a brief (one unified change, refactors allowed with reasons, loosened checks named with reasons). Filing personas review the brief (would it meet my need? no redesign); architect revises once max, keeps final say. Fixer builds brief; architect checks diff vs brief; persona checkers judge their findings + integrity (weakening only where brief names it). Architect re-plans on rejection, A attempts; revised brief may drop but not add findings. Taking on nothing = failed step. Architect grounded in INV-10, INV-12 + owner-written creed; no anchor readings; same mandate at every T. Protocol 4.0.0. Owner found long Q&A rounds exhausting: prefer the simple design, decide minor points and record them.

### change-request-term-reserved

There's no ChangeRequest seed (ADR-005) and no routing exercise (ADR-008). Don't name model elements for proposals/decisions in the protocols: their names and shape are left to the search.

### cooling-schedule-2026-12-16

Build protocol (ADR-008, amended by ADR-012): threshold annealing, no budget. T = T0*alpha^j (alpha=0.977); run FREEZES when T reaches T_min (99 measured steps at T0=10,Tmin=1) OR M=10 measured steps in a row with no new lowest E among kept states. No picks(T)/n0 since ADR-012: T sets only the keep rule. T0 must exceed T_min or no run starts. Fix loop up to A=3 attempts; failed steps don't count. After X=3 failed steps in a row, re-measure current state; after R=2 such re-measurements each followed by X failures, 'stuck'. Also stops on empty F(s). Run OUTPUT = better of final vs lowest-E state over k=3 fresh re-measurements each.

### experiment-v2-decided-2026-12-15-restart-from

v2 (decided 2026-12-15): restart from an empty model. Old erd.md model archived under tag archive/erd-model; v1 code (anneal.py, personas/, prompt.md) deleted 2026-12-17. Anchors are now thirteen (see anchors memory).

### explorer-every-round

SUPERSEDED by ADR-008 (2026-12-17): no explorer, no triage. S0 is still the envelope + empty catalog; threshold accepting kept.

### findings-last-one-round-2026-12-17

Since ADR-008: no rounds. Each measurement stands alone: m=3-5 random products (one tag each), one author per product, fixed panel of all 14 personas. E = 30R+10B+3Maj+1Min + 0.5*size. No triage of findings for energy. A kept neighbour's findings replace the old ones. ADR-012 adds the architect, who chooses which findings a step takes on (see architect-adr-012-2026-12-21).

### multiple-runs-decided-2026-12-16-the-experiment

Build replicates: K=3 runs differing only in seed, each in experiment/results/runs/<id>/ committed to main once when it ends. Output (ADR-008 pt 10): final state vs lowest-E kept state, each re-measured k=3 on fresh draws; lower mean goes to final/. Each output is its own Model arm in the experiment; hypothesis judged on every arm. Model to ship chosen on the separate selection set (experiment-protocol.md), owner approves.

### no-round-zero-2026-12-17

ADR-006 (2026-12-17, is-7zz.25): no round 0. Runs start at round 1 from S0 with an empty benchmark; pins live in round-001/draw.json; one probe per round; dry run plays rounds 1 and 2 at T=10. (Its 'S0 is the first best copy' was undone by ADR-007: no best copy.)

### old-round-1-2-beads-review-ids-epic

Old round 1-2 beads (review-* ids, epic review-ezo, 21 deferred findings) were never pushed to refs/dolt/data and are lost; only closures survive in .beads/interactions.jsonl. Always push beads to the remote (is-7zz.9).

### protocol-is-build-not-experiment

Repo goal = the model (root README is about the model only, links to experiment/experiment.md). experiment/experiment.md follows the owner's classic outline: Title, Question, Hypothesis, Materials, Procedure, Results, Conclusion (ADR-009, 2026-12-17). Building the model is Procedure step 1 (experiment/procedure/build-protocol.md); it tests nothing and its chosen state is the run's 'output' (not 'result'). experiment/procedure/experiment-protocol.md details step 0's experiment parts and steps 2-6. Hypothesis is about AGENTS only: model beats (1) sources alone and (2) the 13 anchors used separately; predicted gain largest on cross-discipline tasks. Panel energy is never evidence for it; E_test dropped.

### protocol-no-bead-ids-or-v1-refs

Neither protocol (experiment/procedure/build-protocol.md, experiment-protocol.md) nor experiment/experiment.md may contain bead IDs (is-7zz.*), beads mentions, or references to the v1 method/archive (owner, 2026-12-16). Keep tracking and history in ADRs and beads.

### rules-are-written-in-python-in-an-unshipped

Rules are written in Python in an unshipped reference checker (no Neo4j/Cypher): implementations of intent-spec are programmatic, so rules should not need translating from a graph query language. Reference syntax (typed refs, qualified ids like jobs.x), id scope and identity are deliberately left to the annealing search, not decided by a human.

### s0-seed-elements-decided-2026-12-16

SUPERSEDED 2026-12-17 by ADR-005 (is-7zz.22, docs/decisions/005-change-and-decision-anchors.md): S0 is just the envelope + empty rule catalog; INV-14 retired. Change and decision records are earned like any concept: two new anchors (PEP 1 for change, MADR 4.0.0 for decisions, both quotable) and a ninth core persona, change-steward. Routing exercise asks every reviewer whether the doc can state the test change as a proposal, route it (RACI) and record the deciding decision; goal 'accountable', evidence = the test change.

### success-definition-decided-2026-12-16

Experiment design (ADR-009, 2026-12-17) must be complete and approved BEFORE the first build run: analysis plan + power estimate fix test-set and selection-set sizes, which anneal prepare reserves; answer keys written from sources only before any model exists. Four conditions: Sources, Summary (control), Anchors (13 write-ups + anchor readings), Model (write-up + model), one Model arm per run. Task scores never feed energy. Judge is separate from the panel and calibrated in step 0.

### v2-process-decided-2026-12-15-findings-rated

v2 process (decided 2026-12-15): findings rated Reject/Blocker/Major/Minor (weights 30/10/3/1). Every persona and role is a versioned skill. One program, anneal (experiment/anneal/; pure core + thin shell), not an agent session, orchestrates; every agent runs in a nono sandbox with network only to the model API and read access only to its context bundle; agents emit JSON, and anneal owns the run's files. ADR-002 (2026-12-16): run state (findings, moves, decisions) is immutable JSON plus an append-only events.jsonl beside the model; beads only tracks building the apparatus. ADR-003 (2026-12-16): a run works in its own directory with no commits until it ends (one commit to main after Evaluate); moves that aren't kept are discarded; every input (whole repositories pinned by commit) is fetched by anneal prepare before any run, and runs never fetch. No human writes into a run: no gates; any invariant or protocol change is decided on main and starts a new run. Anchor versions default to latest stable.

### weight-sweep-decided-2026-12-16

DROPPED by ADR-008 (2026-12-17): no weight sweep and no second research question about weights; departures no longer exist. is-7zz.20 is obsolete.
