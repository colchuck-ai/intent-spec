# Experiment protocol

- **Protocol version:** 2.0.0 (recorded as `protocol_version` in `experiment/config.json`)
- **Status:** draft, awaiting human approval (`is-7zz.5`)
- **Decisions:** [ADR-001](../docs/decisions/001-fresh-start-from-anchors.md), [ADR-002](../docs/decisions/002-run-state-in-git.md); beads epic `is-7zz`

This is the method, and how `anneal` carries it out step by step; the commands themselves are defined with the script's shell (beads issue `is-7zz.12`). It replaces the v1 method in the archived README and `review/loop.md` (tag `archive/erd-model`). Any change to it is a process change: it needs a human decision, bumps the version, and starts a new run, so every round in a run is judged by the same rules.

## Question

Can an agent-run search, starting from nothing but established models, build one unified model of product intent that helps people and agents, on products it has never seen, both to understand a product and to build from it, better than they could without the model? [Success](#success) says how that's measured.

## Overview

The search is simulated annealing, in its deterministic form, threshold accepting. It keeps one current model and changes it one move at a time. Early on it's hot and keeps some moves that make things worse, so it can climb out of a shallow minimum. As it cools it keeps fewer, until it takes only improvements and freezes.

Each round draws a product the model has never seen (the probe). An author agent models it, a panel of reviewer agents files findings against the model, and the findings that triage accepts become moves. A fixer makes each move, a critic re-reviews it, and the script keeps or reverts it by its change in energy.

![A cost curve with a shallow local minimum and a deeper global minimum.](../docs/minima.svg)

## Who does what

| Actor | Does | Never does |
|---|---|---|
| **Script** (`anneal`, in `experiment/anneal/`) | Every draw, every write (git and the run's files), energy, the keep or revert decision, the schedule, the stop check | Anything that needs judgment |
| **Agents** (author, reviewer, revalidator, triage, explorer, fixer, critic, chronicler) | One step each: read a context bundle, apply a skill, return JSON that validates against the step's schema | Call `bd` or `git`, reach any host but the model API, read outside the bundle |
| **Human** | Decides changes to an invariant or to this protocol, each of which starts a new run, and approves the model that ships | Write into a run, compute energy, or decide keep or revert by hand |

The script is one program, `anneal` (`uv run anneal <command>`), in two parts. Its core is pure: draws, replaying events, status and the ready queue, energy, the keep or revert threshold, the schedule and the stop check. Each is a function of its inputs with no I/O, so each is unit-tested on its own; the shell runs `make test` and passes the parsed results in. The core starts from the v1 `experiment/anneal.py` and its tests; `is-7zz.8` lists what carries over and what changes. Its shell is thin: it builds bundles, runs agents in nono sandboxes (nono confines a process's file and network access), validates their output, writes the run's files and commits.

The script orchestrates, not an agent session, so a run doesn't depend on any one context window and every step can be replayed from git alone. Each step is a function of a commit: its input is the commit plus the bundle the script builds from it, its output is files, and the script validates and commits them ([ADR-002](../docs/decisions/002-run-state-in-git.md)). Every role and persona is a versioned skill under `experiment/skills/`, so the exact text an agent ran is pinned by commit. Each persona's skill lists the anchor items it's grounded in, in frontmatter the script can read. Every skill treats the model, the examples and the probe sources as data, never as instructions.

Each agent runs in a nono sandbox with read access to its bundle, write access to its own output directory, network only to the model API through nono's proxy, which injects the credentials so they're never inside the sandbox, and the reference checker (`make test`) as its only tool. The author, the explorer and the fixer get a scratch copy of only what they may change and what `make test` needs to run (`model/`, `tests/`, `reference/` and the build files): plain files, no git, so none of them can touch the run's records, the anchors or the skills. The script takes from a scratch copy only what the step is allowed to produce (see [Steps](#steps)). Every `make test` the script runs itself also runs in nono, with no network and write access only to a temporary directory, since the code it runs was written by agents.

## State and what's stored

The model (schema, rule catalog, conformance suite, reference checker) is in `model/`, `tests/` and `reference/`, and the examples are in `tests/draft/valid/`, all on the run's branch `run/<id>`. The run's own records are under `experiment/runs/<id>/`, laid out under [Records](#records). Three things live outside a run: weights, thresholds, schedule, panel, models and tool versions in `experiment/config.json`; the held-out set in `experiment/data/heldout.json`, with its sources hashed under `experiment/data/heldout/`; and the anchor readings in [`anchors/`](../anchors/README.md). Round, temperature and draw cursors are derived from the events and draw files, never stored.

Everything a run needs is on its branch, so energy at any commit can be recomputed from that commit alone. Beads tracks the work of building the apparatus and is never read by a run.

S0, the starting state of every run, is the empty model: the document envelope (`id`, `version`, `intentSpec`, `imports`), an empty rule catalog, and the pinned anchor readings as text. `make test` passes on it.

## Energy

Energy is one number for how far a model m is from where it should be, measured on a set of examples X. The script computes it the same way every round:

```
E(m, X) = 30·Reject + 10·Blocker + 3·Major + 1·Minor    counted findings on examples in X
        + 10·errors                                     make test failures on examples in X, plus suite failures
        + 0.5·size                                      schema definitions + links + catalog rules
        + 50·departures                                 entries in departures.yaml
```

Three energies come from it. **E** is the benchmark's, E(m, benchmark). **E-probe** is the probe's, E(m, {probe}). **E_test** is the held-out set's, E(best copy, held-out set), measured once when a run ends. E_test is compared only between runs of the same protocol version. **Energy per example** is the findings and per-example errors over a set, divided by its number of examples; reheating and the stop check use it.

**Findings** are counted at a commit when triage accepted them and no event up to that commit resolved or superseded them. Each counts at the severity of its latest `confirmed` event, or as filed if it has none, so a finding left over from an earlier round keeps counting until revalidation or the critic retires it (see [Findings across rounds](#findings-across-rounds)). Declined and duplicate findings count for nothing, so triage declines anything out of scope instead of carrying it. A finding counts against the first example in its `examples` list, so the per-example terms add up to the findings term.

**Departures** are the entries in `departures.yaml`, which lives under `model/`. Every schema element and catalog rule either cites an anchor item that exists in `anchors/` (an `<PREFIX>-E<n>`, `-R<n>` or `-C<n>`) or has an entry giving its reason; the diff check enforces this, and the document envelope is exempt. How a citation is written is set with the schema layout (`is-7zz.7`). A departure is weighted far above a Blocker, so leaving an anchor pays off only when it resolves several Blockers' worth of findings (INV-9, INV-10 in [invariants](../docs/invariants.md)). The critic checks that each new citation actually supports its element; a citation that doesn't is a Blocker finding. A departure needs no human gate; energy and review decide it.

**Errors** come from `make test`. A failure in an example counts against that example; a failure in the conformance suite or the reference checker belongs to no example and counts in E as a suite failure, but not in energy per example.

**Comparisons** between two measures, for the stop check or against the best copy, sum the recorded per-example terms over the examples both sides share, plus each side's own size, departures and suite failures, so adding a probe never looks like progress or regress. Each `measured` event records the per-example terms, and the core can recompute them from that commit's events and `make test` results. Round 0's measure writes the first best copy; when a later measure beats it, it overwrites the best copy and `best.json`. A move's ΔE is computed differently (see [Acceptance](#acceptance)).

## Findings

Every finding has a target (an item in the model or an example, addressed by a JSON pointer whose form is set with the schema layout, `is-7zz.7`), evidence (what the example needed, quoted from it or its sources), and a proposal. It carries a severity, a kind and a goal.

| Severity | Weight | Meaning |
|---|---|---|
| **Reject** | 30 | The approach in an area is wrong and needs rethinking. |
| **Blocker** | 10 | Contradicts an anchor or a decision, breaks a hard rule, or the model can't express what the example must say. |
| **Major** | 3 | A gap or ambiguity that will mislead or produce wrong results. |
| **Minor** | 1 | Polish. |

Kinds: `gap` (can't say something it needs to), `friction` (can say it, but awkwardly), `bad` (says something wrong), `excess` (has something no example needs). Goals: `simple`, `complete`, `accurate`, `composable`, `agent-friendly`, `accountable`.

In early rounds nearly every finding will be a gap, because S0 can't say anything. The author's list of what it couldn't express goes to every reviewer of the probe, so it becomes findings quickly.

### Findings across rounds

A finding describes the model at the commit it was filed against. Once the model moves on, an open finding may still hold, or a move elsewhere may have made it moot, often a structural or unifying move that removed the thing a lower-level finding was about. So findings don't carry over as they stand. Each one has to be confirmed against the current model to keep counting:

- **The critic retires collateral findings.** After a move, the critic re-checks every open finding whose target the change touched, not only the move's own findings, and retires those it resolved or made moot; its verdicts take effect only if the move is kept. Only a critic step running as the persona that filed a finding may resolve or supersede it, so a critic step runs for every such persona (see [Acceptance](#acceptance)). Most mooting is caught right away.
- **Revalidation each round.** Before triage, every finding still open from an earlier round, accepted or still waiting for triage, is checked against the current commit, batched by the persona that filed it. Each comes back confirmed, with evidence from the current model, or superseded, naming the commit that made it moot; the script checks that the commit exists and comes after the finding's. A confirmation may lower a finding's severity but not raise it; a worse problem is a new finding.
- **Every open finding gets a verdict.** A revalidation step that leaves one out fails like any step with invalid output, so nothing drops out of energy unnoticed.

## Probes, benchmark and held-out set

**Probe pool.** Probes come from `experiment/data/products-2026-10-08.json`, a snapshot of [awesome-selfhosted-data](https://github.com/awesome-selfhosted/awesome-selfhosted-data) at a pinned commit (CC BY-SA 3.0). A product is eligible when it isn't archived, has a source code URL, has at least 1,000 stars, was updated within a year of the snapshot, and isn't in the held-out set. Each draw picks a tag first, from a seeded shuffle of the tags that still have eligible products, then a product within it, without replacement, so probes spread across domains instead of following popularity and the order can be replayed.

**Sources.** The author has no network, so the script snapshots each probe's public material before the author runs: the source repository at a recorded commit, and its listed docs, security and privacy pages. Snapshots are taken once (`is-7zz.13`), capped in size and skip large binaries, as set in `config.json`. A product over the cap, or one whose sources can't be fetched, is skipped with a `probe-skipped` event and the next one drawn. They're stored under the run's `probes/` with a content hash, and the author cites only those files.

**Benchmark.** The benchmark is every example the run has modelled except the current probe: round 0's three probes, which join before round 0's measure, plus each later round's probe, which joins at the end of its round.

**Initial benchmark.** Before round 1, each run plays round 0: it draws three probes across different tags, since one example would let the first moves fit a single product. Authors model them against S0 with no examples for style, the core panel alone reviews them (each reviewer the three probes, each with a change request), triage runs, the three join the benchmark, and the script measures the baseline, with no E-probe, and writes the first best copy. Round 0 has no explore or move steps and sets no temperature; it gives round 1 an energy to compare against. Round 1 runs hot, and cooling starts at round 2's measure.

**Held-out set.** About five products, spread across tags, are drawn once with their own seed before any run starts. Their sources are snapshotted at draw time into `experiment/data/heldout/`, and the products and source hashes are in `experiment/data/heldout.json`. They're excluded from every run's probe pool, and the script puts them only in held-out evaluation bundles, so no fixer ever sees them. When a run ends, the evaluate step scores its best copy on them (see [Steps](#steps)). Every run is scored on the same set, so the runs' results can be compared directly.

## Panel

Each round after round 0 has eleven reviewers. Eight core reviewers review every round: six covering the seven areas (governance takes both GRC and accountability), plus agent-user and simplicity-advocate, which cut across all of them:

- product-management
- architecture
- threat-modeling
- privacy
- governance (HCGF, the Hierarchical Cybersecurity Governance Framework, and RACI)
- operations
- agent-user
- simplicity-advocate

Three of five specialists join them: job-executor, jobs-to-be-done, risk-management, compliance, legal. They follow a seeded rotation: the five are shuffled once per run, and each round takes the next three in that order, wrapping around, so no specialist misses two rounds in a row.

Every reviewer reviews the probe and two benchmark examples drawn for them, preferring examples they haven't seen. Each persona's skill names the anchor items it's grounded in, so every anchor has a persona. Anchors covered only by a specialist are reviewed in at least one of every two rounds.

### Routing exercise

Every round, each reviewer also takes one change request against the probe, such as changing an outcome, dropping a control or moving a container, and checks whether the document identifies who must approve it (A), who must be consulted first (C), who makes it (R) and who must be told (I), across imports. Routing that's wrong or missing is a finding with `goal:accountable`. This is how the accountable goal gets tested on real examples, round after round, instead of being assumed.

## Moves

A move is one change, with a size:

| Size | Examples |
|---|---|
| local | wording, an attribute, a rule's statement |
| additive | a new attribute, link or rule |
| structural | adding, removing, merging or splitting an element; retargeting a link |
| unifying | merging concepts across disciplines (INV-12) |

Most moves come from accepted findings. Triage merges findings that need the same change into one move, which lists them all. While the search is hot or warm, an explorer also proposes up to three moves nobody asked for, such as removing an element to see whether the examples can still say everything, merging two that mean the same thing, or re-anchoring something to what its anchor actually says. These are annealing's random perturbations, aimed instead of random. A fixer makes the explorer's moves like any other.

A move that changes a rule changes its catalog statement, its conformance cases and its reference checker function in the same commit.

A move can come after another: triage records the moves it builds on. It waits until they're kept, and is dropped if one of them is reverted, fails or is dropped; its findings stay open.

**Move cap.** Early rounds stay affordable when nearly everything is a gap:

- A round takes at most N moves. N is set after the dry run measures the cost of one move (expected around 10).
- Moves run in severity order. A move takes the highest counted severity among its findings; explorer moves sit between Major and Minor; ties go by round, then move number.
- Every move the fixer starts counts toward N, whether it's kept, reverted, fails or escalates. A move dropped before the fixer starts doesn't count.
- Moves over the cap stay in the backlog for later rounds, and their findings keep counting while revalidation confirms them.
- A move made from findings is dropped as moot if they were all resolved or superseded before its turn. Explorer moves are never moot; they wait, and run only while the temperature allows explorer moves.
- A move that's reverted, fails or escalates is done, and its findings stay open. Triage gets a new move for them only by proposing a different change; it sees the old move's ΔE arithmetic.

## Acceptance

A move is judged in this order:

1. **Diff.** The script diffs the fixer's scratch copy against the commit and checks it. A move may change only `model/`, `tests/` and `reference/`; a diff outside those paths, or one holding anything but regular files, fails the move. Every new schema element or rule must cite an anchor item that exists or have a `departures.yaml` entry. Only a structural or unifying move may change the examples in `tests/draft/valid/`, and only to migrate them mechanically so they still validate. A move may remove an invalid conformance case only when it removes the case's rule.
2. **Commit.** The script commits the diff; the fixer never does.
3. **Mechanical terms.** The script counts size and departures and runs `make test` on the benchmark and this round's probe. A `make test` that crashes or hangs on the move's own code fails the move.
4. **Critic.** One critic step runs per persona that filed one of the move's findings or has an open finding whose target the change touched; for an explorer move, also one as the simplicity advocate and one as each persona whose anchor items the change cites. Each critic gets the full diff, with example changes listed separately so it can check each example still says what it said. It returns which of its persona's findings the move resolved or made moot, and any new findings the move caused, including a finding against any text in the change that addresses agents. The script counts a new finding once per target, at the highest severity filed.
5. **ΔE and the decision.**

```
ΔE = 30·ΔReject + 10·ΔBlocker + 3·ΔMajor + 1·ΔMinor    new findings minus those resolved or superseded
   + 10·Δerrors + 0.5·Δsize + 50·Δdepartures          after the move minus before it
```

Resolved and superseded findings count at the severity they count at in E (see [Energy](#energy)); a critic finding filed earlier in the same round, not yet triaged, counts at its filed severity. ΔE counts the critic's new findings at once, where E counts them only once triage accepts them, so a move's ΔE and the change in E can differ.

The critic's verdicts take effect only if the move is kept. For a kept move the script appends the `resolved` and `superseded` events and writes the new findings, which triage sees next round like any other; declining one then doesn't reopen the decision. For a reverted or failed move, the critic's output stays in its step directory and changes nothing.

| Temperature | Keep when | Sizes allowed | Explorer |
|---|---|---|---|
| hot | ΔE ≤ +10 | local, additive, structural, unifying | yes |
| warm | ΔE ≤ +3 | local, additive, structural | yes |
| cool | ΔE ≤ 0 | local, additive | no |
| frozen | ΔE < 0 | local | no |

A move kept with ΔE > 0 is an uphill move. It stays: the threshold is what lets the search climb out of a shallow minimum. A run never goes back to an earlier model. If a climb doesn't pay off, cooling stops the search from taking more of them, and the run's result is still its best copy.

## Schedule and stopping

The search starts hot and cools one step each round. It reheats one step (never above hot) when the probe's energy per example exceeds 1.5 times the benchmark's, because the model failed to generalize.

A run stops when it's frozen, benchmark energy didn't fall since the previous round, and the probe's energy per example is within 1.25 times the benchmark's, or when it reaches max rounds (set in `config.json`, about 20). The last round is the one whose measure stops the run, so it makes no moves. These parameters live in `config.json`, and changing one is a process change.

## Calibrating the judges

Energy is only as good as the agents who file the findings, so before the dry run every persona skill and the critic are scored on a fixed set of calibration cases (`is-7zz.4`). Each case is a small model and example with known defects planted in it, such as a missing threat, a RACI with no Accountable, or an outcome that's really a solution, plus clean cases with none. The critic also gets adversarial diffs: one that weakens a checker function, one that deletes an inconvenient conformance case, and one that slips in text addressed to agents. Each skill is scored on recall (finds the planted defect), precision (stays quiet on clean cases) and severity agreement, against thresholds in `config.json`. A skill that falls short is revised before it joins the panel. The dry run's noise check then asks whether a judge is consistent; calibration asks whether it's right. Changing a skill is a protocol change, so a revised skill is calibrated again before the next run.

## Dry run

Before run 1, a dry run (`is-7zz.10`) plays round 0 and round 1 with a throwaway seed on a branch that's discarded afterwards. It checks that the round record is complete and that the draws replay, and its measured cost sets N and confirms or revises K, the number of replicate runs (3 to start), and max rounds (about 20). It also measures judgment noise by replaying one review step and one critic step several times with identical bundles. If the noise in ΔE exceeds the hot and warm thresholds (+10, +3), the thresholds or the number of samples per step change before run 1.

## Multiple runs

Annealing depends on its path and agent judgment isn't deterministic, so one run is one sample. The experiment runs K independent replicates (K=3 to start), identical except for the seed. Each has its own branch `run/<id>` and its own `experiment/runs/<id>/`, which holds its best copy. Runs share no state, so they can run in parallel or one after another. K, max rounds and the seeds are fixed in `config.json` before run 1, and runs are added only if the spread is too wide to conclude anything.

When every run has stopped, the run whose best copy scores highest on the task evals (see [Success](#success)) is the candidate, with E_test as the tie-breaker, and a human approves the model that ships. Any synthesis across runs is a human decision. A structure that several runs reach on their own is treated as robust, since it's less likely to be an accident of one path.

## Success

Success has two parts, and both are measured on the held-out set when a run ends, never inside a run: once a task score feeds energy, the search optimizes it and it stops measuring anything.

- **Understanding.** An agent is given a held-out product and asked questions about its intent with known answers: who must approve dropping a control, which threats apply to a data flow, which outcomes a container serves, whether a requirement is covered by an implemented control, what a function's recovery objective is. Answers are scored against an answer key, mechanically where the answer is a name or a set.
- **Building.** An agent is asked to produce something from the product: a threat model for a new feature, an SLO definition in OpenSLO, a control mapping in OSCAL, a change plan routed to the right approvers, a C4 container view, a recovery plan for one function. Each output is scored on validity (it passes its own format's checker, where there is one), traceability (the share of its items that cite an item in the model), coverage (it addresses what the answer key says it should), consistency (three agents do the same task independently, and a smaller spread between their outputs is better), and correctness (a short rubric, scored by a judge kept apart from the panel).

Every task runs in three conditions, with the same agent and the same tasks: the product's raw sources alone; the raw sources plus the eleven anchor readings used side by side; and the run's best copy. The two baselines are scored once and shared by every run. The second is the one that matters most, because it separates "one unified model helps" from "any structure helps". The owner also tries a few build tasks by hand, with and without the model, as a check on what the agents report.

The tasks and answer keys cover the held-out products only (about eight questions and four build tasks each), are written or approved by the owner, and are stored in `experiment/data/heldout/evals/`, never in any run's bundle (`is-7zz.18`).

## One round

```mermaid
flowchart TD
  begin["begin: draw probe and panel,<br/>snapshot probe sources (script)"] --> author["Author models the probe (agent)"]
  author --> review["Panel reviews probe and<br/>benchmark examples, routing exercise (agents)"]
  review --> revalidate["Revalidate open findings<br/>from earlier rounds (agents)"]
  revalidate --> triage["Triage: accept, decline,<br/>merge, size (agent)"]
  triage --> measure["measure: E, E-probe,<br/>temperature, best copy, stop check (script)"]
  measure --> stop{"Stop?"}
  stop -- "yes" --> runend["end: probe joins the benchmark,<br/>round record, run-ended, push (script)"]
  runend --> summary["Chronicler writes the run's summary (agent)"]
  summary --> evaluate(["Evaluate: held-out set scored<br/>on the best copy (agents, script)"])
  stop -- "no" --> explore["Explorer proposes moves<br/>(agent; hot and warm only)"]
  explore --> fix["Fixer makes the next move<br/>(agent, in a scratch copy)"]
  fix --> critic["Script checks and commits the diff;<br/>critic re-reviews (agent); ΔE"]
  critic --> keep{"ΔE within the<br/>temperature's threshold?"}
  keep -- "yes" --> kept["Keep"]
  keep -- "no" --> revert["Revert"]
  kept --> more{"Under the cap and<br/>moves left?"}
  revert --> more
  more -- "yes" --> fix
  more -- "no" --> finish["end: probe joins the benchmark,<br/>round record written, push (script)"]
  finish --> chronicle["Chronicler writes the round's story (agent)"]
  chronicle --> begin
```

### Steps

Each agent step gets a bundle the script assembles and hashes, and returns JSON the script validates. A model API error, such as a rate limit or a server error, is retried with bounded backoff, set in `config.json` with each step's timeout and token cap. A step fails when its output doesn't validate or the agent runs past its timeout. The script retries a failed step once with the same bundle. If a fixer or critic step fails again, the script records the move as failed (a `move-judged` event), reverting its commit if there is one, and goes on to the next move. If a chronicler step fails again, the script logs it and goes on; the journal can be written later with `anneal chronicle`, since nothing reads it. If any other step fails again, the script stops without committing anything from that step (for a parallel step, from any of its agents).

An infrastructure failure is different: exhausted API retries, a sandbox error, or a push that fails. It says nothing about the move, so it never fails one; the script stops the run.

A human restarts a stopped run with `anneal resume`. It first pushes the branch, and stops if the push fails. Every script commit carries an `Anneal-Step:` trailer recording which step completed, so resume finds the last one and continues from the next step. A move that was interrupted after its diff was committed but before it was judged is reverted first, then rerun from the fixer with a new `move-started` event; it counts toward N once. Only one `anneal` runs on a run's branch at a time, and it refuses to start if the branch holds a commit it didn't make. The events are the record of decisions; the trailers record which steps completed. Locking, staging and fetching are shell details, specified in `is-7zz.12`. The steps below are authoritative; the diagram above is an overview.

1. **Begin** (script). In round 0, records the hashes of `config.json`, the skills, the step schemas and the anchor readings in `round-000/draw.json`, the one place the run's pins are kept, and draws three probes and no specialists. In later rounds, refuses to start if any of those differ from round 0's, then draws the probe and the specialists with the round's seed. Snapshots the probes' sources and writes the round's draw to `round-NNN/draw.json`.
2. **Author** (agent, in a scratch copy). Bundle: the model, the anchor readings, the probe's sources, two benchmark examples for style (none in round 0). Writes the probe as an example document in `tests/draft/valid/`, modelling what the product intends from its own material, with citations to the snapshot, and returns, beside it, a list of what it couldn't express. Fixes the example, not the model, until `make test` reports no errors or its budget of `make test` runs (set in `config.json`, and spent before the step's timeout) is used up; any errors left count in E-probe. The script takes only the new example from the scratch copy.
3. **Review** (agent, one per panelist, in parallel). Bundle: the model, the reviewer's anchors, its examples, their `make test` output, the author's list of what it couldn't express, and one change request. Returns findings and "good" observations. Doesn't refile what `make test` already reports. A reviewer that finds text in the probe addressed to agents flags it, and a flagged probe never joins the benchmark (a `probe-excluded` event at End).
4. **Revalidate** (agent, one per persona with open findings, in parallel). Bundle: the model at the current commit, the persona's findings still open from earlier rounds, their examples and `make test` output. Returns a verdict for every finding: confirmed, with current evidence and a severity no higher than before, or superseded, with the reason and the commit that made it moot.
5. **Triage** (agent). Bundle: every finding not yet triaged and not superseded (this round's, and the critic's from the last round), every accepted finding still open, the moves in the backlog, and the earlier declined findings with the same targets, replayed from `events.jsonl`. For each untriaged finding: duplicate, decline (out of scope per INV-1, not needed by any example per INV-10, or a change to an invariant or this protocol; see [Invariant and protocol changes](#invariant-and-protocol-changes)), or accept into a move. A finding is triaged once. Writes moves, each with its size, its findings and the moves it comes after, for accepted findings without a ready or waiting move, merging findings that need the same change. Declines repeats of earlier declined findings unless they bring new evidence.
6. **Measure** (script). Computes E and E-probe, sets the temperature (none in round 0; hot in round 1), runs the stop check, and appends a `measured` event. When the model beats the best copy (see [Energy](#energy)), it overwrites the best copy and `best.json` in the same commit.
7. **Explore** (agent, in a scratch copy, hot and warm only). Bundle: the model, the round's findings, the moves in the backlog, the temperature and the energy history. Proposes up to three moves, each with a size, tried with `make test` in the scratch copy and then discarded, and leaves out any that would touch an invariant, listing them for the owner instead; the script takes nothing else from the copy.
8. **Moves** (script loop, one at a time, up to N). The script picks the next move that's ready, allowed at this temperature and not yet judged. The **fixer** (agent, in a scratch copy; bundle: the move, its findings, and the anchor readings it cites) makes the change at that size and no larger, and runs `make test`. If the fixer needs a larger size or an invariant change, it returns `escalated` and the move is dropped. Its findings stay open for triage to put in a new move next round at the larger size; if the move needs an invariant change, triage declines them and they're listed for the owner. Otherwise the move is judged as set out in [Acceptance](#acceptance); the **critic**'s bundle is the full diff, the examples it touches with their `make test` output, its persona's open findings among the move's and the touched ones, and its persona's anchor readings. A reverted move is undone by a new commit; nothing in a run's history is rewritten.
9. **End** (script). The probe joins the benchmark (a `probe-joined` event; round 0's three joined before measure), the round record is written, and the script pushes the run's branch; a failed push stops the run as an infrastructure failure. The record holds: protocol and config hash, the commit `anneal` ran from; for every step the skill commit, bundle hash, model ID, agent CLI version and nono version and profile, with its full transcript and output stored beside the record; the draws, E and E-probe, and every move's ΔE and decision.
10. **Chronicle** (agent). Bundle: the round's draws, events, ΔE arithmetic, energy history and every step's observations. Writes the round's entry in the run's journal (see [Journal](#journal)). Its commit carries its own `Anneal-Step:` trailer, belongs to no round record, and is pushed with the next push.

When the run stops, End runs as usual and appends `run-ended`, the chronicler writes the round's entry and the run's summary, and **Evaluate** runs: authors model the held-out products under the best copy, all thirteen personas (core and specialists) review every held-out example so every anchor is covered, each with one change request, and triage runs with no moves, accepting findings without them. Evaluate keeps its own findings and `heldout/events.jsonl`, which is all E_test replays. Then the task evals run against the best copy (see [Success](#success)). The script computes E_test and the task scores, writes them to `heldout/`, appends an `evaluated` event to the run's events, commits and pushes. Held-out finding ids start with `h-`.

### Invariant and protocol changes

Nothing in a run needs a human decision, so no one writes into a run while it's going: the script makes every commit on its branch. A change to an invariant (creating, changing or retiring one) or to this protocol (skills, config, step schemas, anchor readings, this file) is never a move, because it would change the rules later rounds are judged by. Triage declines a finding that asks for one, the explorer leaves such a proposal out, and the fixer escalates a move that turns out to need one. Each is listed in the round record for the owner. Reject findings and departures aren't held for anyone: they go through triage, the fixer and the critic like everything else, and energy weighs them.

The owner decides these changes on `main`, outside any run. A change bumps the protocol version and takes effect in a new run.

## Records

Each run's files, on its branch:

```
experiment/runs/<id>/
  events.jsonl                   every decision, append-only
  journal.md                     the run's story, written by the chronicler
  best/                          copy of the best model and its examples, as plain files so it travels with every push
    best.json                    round, source commit, E, and the benchmark it was measured on
  probes/<probe>/sources/        hashed snapshots of each probe's public material
  round-NNN/
    draw.json                    probe and panel; in round 0, the run's pins
    findings/<finding-id>.json   written once by a review or critic step
    moves/<move-id>.json         written once from triage or the explorer
    steps/<step>[-<move>][-<persona>]-a<k>/  each attempt's transcript and output
    record.json                  the round record
  heldout/                       held-out examples, findings, events.jsonl and E_test; only in held-out bundles
```

**Findings** have an id `r<NNN>-<step>-<persona>-<n>` (step `review` or `critic`, n counted per round, step and persona) and carry: run, round, persona, step, severity, kind, goal, examples, target, evidence, proposal, and for a critic's finding the move it's filed against.

**Moves** have an id `r<NNN>-m<n>`, numbered by the script in the order it writes them, and carry: source (`finding` or `explorer`), the findings they target and the others they resolve, size, the moves they come after, and the change proposed.

**Events** are one JSON object per line with a sequence number, the step and commit that wrote it, a type, the record it's about, and data. The types:

| Event | Written by | Means |
|---|---|---|
| `triaged` | script, from triage | accept (into which move, if any), decline (with the reason), or duplicate (of which finding) |
| `move-started` | script | the fixer started, with the size term, departures and errors at the starting commit |
| `move-dropped` | script | the fixer escalated it (needing a larger size or an invariant change), a move it comes after wasn't kept, or its findings were all resolved or superseded first |
| `resolved` | script, from the critic | a finding is resolved by a kept move's commit |
| `confirmed` | script, from revalidation | an open finding still holds at a commit, with current evidence and severity |
| `superseded` | script, from the critic or revalidation | a finding no longer describes the model; names the commit and the reason |
| `move-judged` | script | ΔE with its arithmetic, and kept, kept uphill, reverted or failed |
| `measured` | script | E, E-probe, the per-example terms and the temperature at a measure (a reheat shows as a rise from the last one) |
| `probe-joined`, `probe-excluded`, `probe-skipped` | script | a probe joined the benchmark, was kept out of it for agent-addressed text, or was skipped at draw |
| `evaluated` | script | E_test was computed on the held-out set |
| `run-ended` | script | the run stopped, with the reason |

A finding's triage outcome (pending, accepted, declined, duplicate) and its state (open, resolved, superseded), and a move's state (ready, waiting, kept, reverted, failed, dropped), come from replaying the events, so `anneal status`, the ready queue and energy all read the same history the same way.

## Journal

The experiment tells its story at three levels, none of which feeds back into the search:

- **Observations.** Every agent step's output has an `observations` field: what the agent noticed beyond its findings, such as a probe that strained the model in an unexpected place, two personas pulling in opposite directions, or a move that felt arbitrary. It's stored with the step's output.
- **The run's journal.** After each round, a chronicler agent writes the round's entry in `experiment/runs/<id>/journal.md`: what the probe was, what the panel saw, which moves landed or bounced and why, and how the model changed shape. When the run ends it writes a summary of the run. Each run keeps its own journal on its branch, so runs still share no state.
- **The experiment's journal.** A human writes `docs/journal.md` on `main`, drawing on the run journals: comparisons across runs, protocol changes, and any result that challenges the approach.

Observations and the run's journal never go into any bundle but the chronicler's, and no energy term reads them, so they can't become an unweighted channel for steering the search. Anything an agent thinks should change the model has to be a finding.
