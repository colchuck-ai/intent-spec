# Experiment protocol

- **Protocol version:** 2.0.0 (recorded as `protocol_version` in `experiment/config.json`)
- **Status:** draft, awaiting human approval (`is-7zz.5`)
- **Decisions:** [ADR-001](../docs/decisions/001-fresh-start-from-anchors.md), [ADR-002](../docs/decisions/002-run-state-in-git.md); beads epic `is-7zz`

This is the method and the runbook in one place. It replaces the v1 method in the archived README and `review/loop.md` (tag `archive/erd-model`). Any change to it is a process change: it needs a human decision, bumps the version, and starts a new run, so every round in a run is judged by the same rules.

## Question

Can an agent-run search, starting from nothing but established models, build one unified model of product intent that generalizes to products it has never seen?

## Overview

The search is simulated annealing, in its deterministic form, threshold accepting. It keeps one current model and changes it one move at a time. Early on it's hot and keeps some moves that make things worse, so it can climb out of a shallow minimum. As it cools it keeps fewer, until it takes only improvements and freezes.

Each round draws a product the model has never seen (the probe). An author agent models it, a panel of reviewer agents files findings against the model, and the findings that triage accepts become moves. A fixer makes each move, a critic re-reviews it, and the harness keeps or reverts it by its change in energy.

![A cost curve with a shallow local minimum and a deeper global minimum.](../docs/minima.svg)

## Who does what

| Actor | Does | Never does |
|---|---|---|
| **Script** (`experiment/run.py`, on `anneal.py`) | Every draw, every write (git and the run's files), energy, the keep or revert decision, the schedule, the stop check | Anything that needs judgment |
| **Agents** (author, reviewer, triage, explorer, fixer, critic) | One step each: read a context bundle, apply a skill, return JSON that validates against the step's schema | Call `bd` or `git`, reach any host but the model API, read outside the bundle |
| **Human** | Approves gates: anything that touches an invariant, adds a departure, is rated Reject, or changes this protocol | Compute energy or decide keep or revert by hand |

The script orchestrates, not an agent session, so a run doesn't depend on any one context window and every step can be replayed from git alone. Each step is a function of a commit: its input is the commit plus the bundle the script builds from it, its output is files, and the script validates and commits them ([ADR-002](../docs/decisions/002-run-state-in-git.md)). Each agent runs in a nono sandbox with read access to its bundle, write access to its own output directory (a scratch worktree for the fixer), network only to the model API through nono's proxy, and the reference checker (`make test`) as its only tool. Every role and persona is a versioned skill under `experiment/skills/`, so the exact text an agent ran is pinned by commit.

## State and what's stored

| What | Where |
|---|---|
| The model: schema, rule catalog, conformance suite, reference checker | `model/`, `tests/`, `reference/` on the run's branch `run/<id>` |
| Examples (benchmark and probes) | `tests/draft/valid/` on the run's branch |
| Best model so far | git tag `best/<id>` and its sha in the run's `state.json` |
| Round, temperature, seed, cursors, energy history | `experiment/runs/<id>/state.json` |
| Round records | `experiment/runs/<id>/round-NNN/record.json` |
| Probe sources | `experiment/runs/<id>/probes/<probe>/sources/`, hashed |
| Weights, thresholds, schedule, panel, models, tool versions | `experiment/config.json` |
| Findings and moves | `experiment/runs/<id>/round-NNN/findings/` and `moves/`, written once |
| Every decision about them | `experiment/runs/<id>/events.jsonl`, append-only |
| Gates | `experiment/runs/<id>/gates/` |
| Anchor readings | `anchors/` |

The full layout is under [Records](#records). Everything a run needs is on its branch, so energy at any commit can be recomputed from that commit alone. Beads tracks the work of building the apparatus and is never read by a run.

S0, the starting state of every run, is the empty model: the document envelope (`id`, `version`, `intentSpec`, `imports`), an empty rule catalog, and the pinned anchor readings as text. `make test` passes on it.

## Energy

Energy is one number for how far the model is from where it should be, computed by the script the same way every round:

```
E(S) = 30·Reject + 10·Blocker + 3·Major + 1·Minor    open accepted findings on examples in S, backlog included
     + 10·errors                                     make test failures on examples in S
     + 0.5·size                                      schema definitions + links + catalog rules
     + 50·departures                                 uncited schema elements + departures.yaml entries
```

**Findings** count only once triage accepts them, and stop counting when an event resolves or supersedes them. Rejected and duplicate findings count for nothing, so triage rejects anything out of scope instead of carrying it. Accepted findings left over when a round hits its move cap stay open and keep counting, so a backlog can't hide.

**Departures** are counted statically. A schema element or catalog rule that cites no anchor item (an `<PREFIX>-E<n>`, `-R<n>` or `-C<n>` from `anchors/`) counts as one, and so does each entry in `departures.yaml`. A departure is weighted far above a Blocker, so leaving an anchor pays off only when it resolves several Blockers' worth of findings (INV-9, INV-10). An entry in `departures.yaml` needs a resolved human gate.

**Errors** come from `make test`, so a move that breaks the conformance suite or the reference checker costs energy until it's fixed.

**Comparisons** between rounds always use the same S: the benchmark as it stood at the earlier round, so adding a probe never looks like progress or regress. Energy per example counts only the findings and errors terms, divided by the number of examples. Reheating and the stop check compare it between the probe and the benchmark.

## Findings

Every finding has a target (an item in the model or an example), evidence (what the example needed, quoted from it or its sources), and a proposal. It carries a severity, a kind and a goal.

| Severity | Weight | Meaning |
|---|---|---|
| **Reject** | 30 | The approach in an area is wrong and needs rethinking. Always a human gate. |
| **Blocker** | 10 | Contradicts an anchor or a decision, breaks a hard rule, or the model can't express what the example must say. |
| **Major** | 3 | A gap or ambiguity that will mislead or produce wrong results. |
| **Minor** | 1 | Polish. |

Kinds: `gap` (can't say something it needs to), `friction` (can say it, but awkwardly), `bad` (says something wrong), `excess` (has something no example needs). Goals: `simple`, `complete`, `accurate`, `composable`, `agent-friendly`, `accountable`.

In early rounds nearly every finding will be a gap, because S0 can't say anything. That's expected: the author's "Couldn't express" section is the first source of moves.

## Probes, benchmark and held-out set

**Probe pool.** Probes come from `experiment/data/products-2026-10-08.json`, a snapshot of [awesome-selfhosted-data](https://github.com/awesome-selfhosted/awesome-selfhosted-data) at a pinned commit (CC BY-SA 3.0). A product is eligible when it isn't archived, has a source code URL, has at least 1,000 stars, was updated within a year of the snapshot, and isn't in the held-out set. Each draw picks a tag first, from a seeded shuffle of the tags that still have eligible products, then a product within it, without replacement, so probes spread across domains instead of following popularity and the order can be replayed.

**Sources.** The author has no network, so the script snapshots each probe's public material before the author runs: the source repository at a recorded commit, and its listed docs, security and privacy pages. They're stored under the run's `probes/` with a content hash, and the author cites only those files.

**Initial benchmark.** Before round 1, each run draws three probes across different tags, the authors model them against S0, and the script measures the baseline. One example would let the first moves fit a single product.

**Held-out set.** About five products are drawn once, with their own seed, before any run starts (`experiment/data/heldout.json`). They're excluded from every run's probe pool and no fixer ever sees them. At the end of each run, authors model them under that run's final model, the core panel reviews them, and the script computes E_test. Every run is scored on the same set, so final models can be compared directly.

## Panel

Each round has eleven reviewers. Eight core reviewers review every round, one per area plus two that cut across all of them:

- product-management
- architecture
- threat-modeling
- privacy
- governance (HCGF, RACI)
- operations
- agent-user
- simplicity-advocate

Three of five specialists join them: job-executor, jobs-to-be-done, risk-management, compliance and legal. They're drawn by a seeded cycle without replacement, so each appears at least every two rounds.

Every reviewer reviews the probe and two benchmark examples drawn for them, preferring examples they haven't seen. Each persona's skill names the anchor items it's grounded in, so every anchor has a reviewer.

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

Most moves come from accepted findings. Triage merges findings that need the same change into one move, which lists the others it resolves in its `resolves` field. While the search is hot or warm, an explorer also proposes up to three moves nobody asked for, such as removing an element to see whether the examples can still say everything, merging two that mean the same thing, or re-anchoring something to what its anchor actually says. These are annealing's random perturbations, aimed instead of random.

A move that changes a rule changes its catalog statement, its conformance cases and its reference checker function in the same commit, and every new schema element or rule cites the anchor item it comes from.

**Move cap.** A round takes at most N moves, in severity order (Reject, then Blocker, Major, Minor), so early rounds stay affordable when nearly everything is a gap. There's no special first round: round 1 follows the same rules as every other. N is set after the dry run measures the cost of one move (expected around 10). Moves over the cap stay in the backlog for later rounds.

## Acceptance

After a fixer commits a move, the script measures the mechanical part of ΔE (size, departures, errors) with `make test`. The critic re-reviews the affected examples as the persona who filed the target finding and returns which target findings are resolved and any new ones the move caused. ΔE is the weight of new findings plus the mechanical change, minus the weight of findings resolved.

| Temperature | Keep when | Sizes allowed | Explorer |
|---|---|---|---|
| hot | ΔE ≤ +10 | local, additive, structural, unifying | yes |
| warm | ΔE ≤ +3 | local, additive, structural | yes |
| cool | ΔE ≤ 0 | local, additive | no |
| frozen | ΔE < 0 | local | no |

A move kept with ΔE > 0 is an uphill move. If benchmark energy hasn't fallen by the next round, the script reverts it.

## Schedule and stopping

The search starts hot and cools one step each round. It reheats one step (never above hot) when the probe's energy per example exceeds 1.5 times the benchmark's, because the model failed to generalize. If energy rises for two rounds in a row, the script compares the current model with `best/<id>` and asks a human whether to reset to it.

A run stops when it's frozen, benchmark energy didn't fall since the previous round, and the probe's energy per example is within 1.25 times the benchmark's, or when it reaches max rounds (set in `config.json`, about 20). These parameters live in `config.json`, and changing one is a process change.

## Multiple runs

Annealing depends on its path and agent judgment isn't deterministic, so one run is one sample. The experiment runs K independent replicates (K=3 to start), identical except for the seed. Each has its own branch `run/<id>`, `experiment/runs/<id>/`, and best tag `best/<id>`. Runs share no state, so they can run in parallel or one after another. K, max rounds and the seeds are fixed in `config.json` before run 1, and runs are added only if the spread is too wide to conclude anything.

When every run has stopped, the run with the lowest held-out energy E_test ships. A structure that several runs reach on their own is treated as robust, since it's less likely to be an accident of one path.

## One round

```mermaid
flowchart TD
  begin["begin: draw probe and panel,<br/>snapshot probe sources (script)"] --> author["Author models the probe (agent)"]
  author --> review["Panel reviews probe and<br/>benchmark examples, routing exercise (agents)"]
  review --> triage["Triage: accept, reject, merge,<br/>size, gate (agent)"]
  triage --> measure["measure: E, E-probe, uphill reverts,<br/>temperature, best tag, stop check (script)"]
  measure --> stop{"Stop?"}
  stop -- "yes" --> done(["Run ends: held-out evaluation"])
  stop -- "no" --> explore["Explorer proposes moves<br/>(agent; hot and warm only)"]
  explore --> fix["Fixer makes the next move<br/>(agent, in a worktree)"]
  fix --> critic["Critic re-reviews (agent);<br/>script measures ΔE"]
  critic --> keep{"ΔE ≤ threshold?"}
  keep -- "yes" --> kept["Keep"]
  keep -- "no" --> revert["Revert"]
  kept --> more{"Under the cap and<br/>moves left?"}
  revert --> more
  more -- "yes" --> fix
  more -- "no" --> finish["end: probe joins the benchmark,<br/>round record written (script)"]
  finish --> begin
```

### Steps

Each agent step gets a bundle the script assembles and hashes, and returns JSON the script validates before it writes anything. Output that doesn't validate fails the step, and the script retries it once with the same bundle, then stops for a human.

1. **Begin** (script). Refuses to start if `config.json` differs from the run's starting config. Draws the probe and the specialists with the round's seed, snapshots the probe's sources, and writes the round's draw to `round-NNN/draw.json`.
2. **Author** (agent). Bundle: the model, the anchor readings, the probe's sources, two benchmark examples for style. Writes the probe as an example document at the stage that fits the product, modelling what the product intends from its own material, with citations to the snapshot. Ends with a "Couldn't express" section. Fixes the example, not the model, until `make test` reports no errors.
3. **Review** (agent, one per panelist, in parallel). Bundle: the model, the reviewer's anchors, its examples, their `make test` output, and one change request. Returns findings and "good" observations. Doesn't refile what `make test` already reports.
4. **Triage** (agent). Bundle: this round's findings, open findings from the critic, and every earlier finding and decision in the run, replayed from `events.jsonl`. For each finding: duplicate, reject (out of scope per INV-1, or not needed by any example per INV-10), accept with a size, or accept and gate for a human. Merges findings that need the same change into one move and orders moves that build on each other. Rejects repeats of earlier rejections unless they bring new evidence.
5. **Measure** (script). Computes E and E-probe, reverts uphill moves that didn't pay off, sets the temperature, updates `best/<id>`, and runs the stop check.
6. **Explore** (agent, hot and warm only). Bundle: the model, the round's findings, the state. Proposes up to three moves, each tested in a scratch copy with `make test`.
7. **Moves** (script loop, one at a time, up to N). The script picks the next move that's ready, not gated, allowed at this temperature and not yet judged this round. The **fixer** (agent, in a worktree) makes the change at that size and no larger, and runs `make test`. If it needs a larger size, an invariant change or an undeclared departure, it returns `escalated` and the script gates the move. The **critic** (agent) re-reviews. The script measures ΔE and keeps the move or reverts it with a new commit that reverses it.
8. **End** (script). The probe joins the benchmark, and the round record is written: protocol and config hash, `anneal.py` commit, the model ID and skill commit for every step, every bundle hash, the draws, E and E-probe, and every move's ΔE and decision.

### Gates

A move gets a human gate when it would create, change or contradict an invariant, add a departure, change this protocol (skills, config, schemas, this file), or when its finding is rated Reject. The script writes `gates/<gate-id>.json` with the move, the question and `decision: null`. Open gates don't stop a run: gated moves wait and the script skips them.

To decide one, the human sets `decision` to `approve`, `approve-with-changes` or `reject`, writes a `rationale`, and commits on the run's branch. At its next step the script appends a `gate-decided` event, and an approved move is ready in the current or next round. A gate file is the only place a human writes into a run.

### Reverts and resets

Nothing in a run's history is rewritten. A reverted move is undone by a new commit. A reset to `best/<id>`, which needs a human decision, restores the model from the tag in a new commit and appends a `reset` event that supersedes the findings filed against the discarded model.

## Records

Each run's files, on its branch:

```
experiment/runs/<id>/
  state.json                     round, temperature, seed, cursors, energy history
  events.jsonl                   every decision, append-only
  gates/<gate-id>.json           the one file a human edits
  probes/<probe>/sources/        hashed snapshots of each probe's public material
  round-NNN/
    draw.json                    probe and panel
    findings/<finding-id>.json   written once by a review or critic step
    moves/<move-id>.json         written once by triage or the explorer
    record.json                  the round record
```

**Findings** have an id `r<NNN>-<persona>-<n>` and carry: run, round, persona, step, severity, kind, goal, examples, target, evidence, proposal, and for a critic's finding the move it's filed against.

**Moves** have an id `r<NNN>-m<n>` and carry: source (`finding` or `explorer`), the findings they target and the others they resolve, size, the moves they come after, and the change proposed.

**Events** are one JSON object per line with a sequence number, the step and commit that wrote it, a type, the record it's about, and data. The types:

| Event | Written by | Means |
|---|---|---|
| `triaged` | triage | accept (with size), reject (with reason), or duplicate (of which finding) |
| `gate-opened`, `gate-decided` | script | a move is waiting for, or has, a human decision |
| `move-started` | script | the fixer started, with size, departures and errors at the starting commit |
| `escalated` | script, from the fixer | the move needs more than its size allows |
| `resolved` | script, from the critic | a target finding is resolved by a commit |
| `move-judged` | script | ΔE with its arithmetic, and kept, kept uphill or reverted |
| `uphill-reverted` | script | an uphill move reverted at measure |
| `reset` | script, on a human decision | the model was restored from `best/<id>` |

A finding's status (open, accepted, rejected, duplicate, resolved, superseded) and a move's (ready, gated, kept, reverted) come from replaying the events, so `anneal.py status`, the ready queue and energy all read the same history the same way.

## Journal

The script appends to `docs/journal.md` when a human decides a gate, the protocol changes, the search reheats, a run resets to best, an uphill move is reverted, or a run ends. A human adds an entry when a result challenges the approach.
