# Experiment protocol

- **Protocol version:** 2.0.0 (recorded as `protocol_version` in `experiment/config.json`)
- **Status:** draft, awaiting human approval
- **Decisions:** [ADR-001](../docs/decisions/001-fresh-start-from-anchors.md), [ADR-002](../docs/decisions/002-run-state-in-git.md), [ADR-003](../docs/decisions/003-runs-outside-git-inputs-pinned.md), [ADR-004](../docs/decisions/004-seed-change-requests-and-decision-records.md)
- **Scope:** the method, and how `anneal` carries it out step by step. The commands themselves are defined with the script's shell. A change to this document takes effect only in a new run (see [Invariant and protocol changes](#invariant-and-protocol-changes)).

## Question

Can an agent-run search build one unified model of product intent, starting from established models and two seed elements of our own? And can that model help people and agents understand a product it's never seen, and build from it, better than they could without the model? [Success](#success) says how that's measured. The established models are the eleven [anchors](#anchors). It matters because no single discipline's framework covers a whole product, and the frameworks overlap and use different words for the same things.

Product intent is what a product is meant to be, never what's observed at runtime (INV-1, *intent only*). The model is one data model for it across product management, engineering, security, privacy, governance, risk and compliance, and operations. The model has four parts. Three of them make up the published spec: a JSON Schema that fixes the syntax, a rule catalog that states the semantic rules, and a conformance suite of valid and invalid cases that pins both down. The fourth is a reference checker that runs the rules. It stays in this repository and is never released.

A second question follows once the main runs are done: how do the energy weights change how fast a run converges, and how recognizable its model is to each discipline? A heavy departure weight should hold the model close to the anchors, and a light one should give it room to reshape them, which may converge faster but leave a model the disciplines don't recognize as their own. [Weight sweep](#weight-sweep) says how that's tested.

## Anchors

An anchor is an established, published model from one discipline: a framework that practitioners in that field already use to describe one part of what a product is meant to be. Each one answers a single question about a product's intent. Product management asks what job the product is hired for, security asks what can go wrong, operations asks what reliability it promises, and so on. No one of them covers the whole product, and they were written separately, so they overlap and use different words for the same things.

The anchors give the search its context for intent. It doesn't invent concepts from nothing: it starts from these eleven and tries to unify them into one model, so each part of the model traces back to something a discipline already agreed on. Each anchor is pinned to a version and read into numbered items in [`anchors/`](../anchors/README.md): elements (`<PREFIX>-E<n>`, such as `C4-E3`), relationships (`<PREFIX>-R<n>`) and constraints (`<PREFIX>-C<n>`). Every schema element and catalog rule cites the anchor item it comes from. The only exceptions are the document envelope and the two seed elements in S0. An element or rule that cites none is a **departure**: it's declared with its reason in `departures.yaml` and penalized heavily, so the search leaves an anchor only when unifying is worth it (see [Energy](#energy)).

| Area | Anchor | Question it answers |
|---|---|---|
| Product | Ulwick's Outcome-Driven Innovation (JTBD) | What job is the product hired for, and which outcomes define doing it well? |
| Engineering | C4 | What is the software made of, and how do its parts relate? |
| Engineering | DFD3 | Where does data flow, and which trust boundaries does it cross? |
| Security | STRIDE, with the Four Question Framework | What can go wrong? |
| Security | NIST SP 800-30 Rev. 1 | How likely and how harmful is each risk? |
| Privacy | LINDDUN | What can go wrong for the people whose data it handles? |
| GRC | ComplianceForge HCGF | Which controls govern the product, and why? |
| GRC | NIST OSCAL | How are controls, components and responsibilities written down for machines? |
| Operations | OpenSLO | What reliability does the product promise? |
| Operations | NIST SP 800-34 Rev. 1 | How does it keep running, or recover, after a disruption? |
| Accountability | RACI | Who is responsible and accountable for each piece of intent? |

## Overview

Each round, an author agent writes up a new product as an example in the model's format. Reviewers file findings, triage turns the accepted findings into moves, and a fixer makes each move. The script then keeps or discards each move by how much it changes energy.

Energy scores how far the model is from where it should be: a weighted count of its findings, test failures, size and departures (all defined below, and in [Energy](#energy)). Lower is better, and the search tries to lower it. A move's ΔE is the change in energy it causes, and the temperature sets how much of a rise the search tolerates.

The search is simulated annealing in its deterministic form, which is called threshold accepting. It keeps one current model and changes it one move at a time. Early on it's hot and keeps some moves that make things worse, so it can climb out of a shallow minimum. As it cools it keeps fewer, until it takes only improvements and freezes. Classic simulated annealing keeps a worse move by chance. Here, each temperature (hot, warm, cool, frozen) has a fixed limit on how much worse a move may make things, so the same ΔE always gets the same decision. Because uphill moves stay, a run also keeps a best copy: the lowest-energy model it's measured. That copy is the run's result.

![A cost curve with a shallow local minimum and a deeper global minimum.](../docs/minima.svg)

## A run in brief

The words this document uses most:

- **Model**: what the search builds, with the four parts described under [Question](#question), all run with `make test`. Every run starts from S0 (state 0): the envelope, two seed elements and an empty rule catalog. On its own, "model" always means this. The eleven frameworks are "anchors", and the language models agents run on are "LLMs", reached through the model API.
- **Anchor item**: a numbered element, relationship or constraint from one of the eleven [anchors](#anchors). Each schema element and catalog rule cites one or is a **departure**. The envelope and the seed elements are the exceptions.
- **Probe**: a real open-source product the model hasn't seen. The author agent describes it with the model, and that description becomes an example.
- **Example**: one product's intent document, written in the model's format and kept with the model's tests. The model is the format; an example is one product written in it.
- **Benchmark**: the examples from earlier probes. The **held-out set** is about five more products that no run sees until it ends.
- **Persona**: a reviewer's discipline role, written as a skill (a versioned instruction file under `experiment/skills/`) and grounded in specific anchor items. The **panel** is the personas reviewing in a round: eight core reviewers every round, plus three of five rotating **specialists** after round 0 ([Panel](#panel)).
- **Finding**: a problem a reviewer files against the model, with a severity.
- **Triage**: the agent that accepts or declines each finding and groups accepted findings into moves.
- **Move**: one change to the model. A **fixer** agent makes it.
- **Critic**: an agent that re-reviews a move as one persona, once for each persona with a stake in the move ([Acceptance](#acceptance)). Only the persona that filed a finding may resolve it.
- **Explorer**: an agent that proposes moves nobody asked for while the search is hot or warm. Moves waiting to be made are the **backlog**.
- **Run**: one search from S0 until it stops. The experiment runs K of them (3 to start), each for at most max rounds (about 20), after a **dry run** that tests the apparatus. A round makes at most N moves ([Moves](#moves)).
- **E-probe**: the energy measured on the current probe alone, which shows whether the model holds up on a product it hasn't seen ([Energy](#energy)).
- **Bundle**: the files the script gives an agent for one step; the agent sees nothing else.

A run goes like this:

1. Before the first run, the judges are calibrated, a human signs off on the paraphrased anchor readings and `anneal prepare` draws and pins every product the runs will read. Then a dry run tests the apparatus ([Inputs](#inputs), [Dry run](#dry-run)).
2. Round 0 models three probes and measures a starting energy ([Initial benchmark](#probes-benchmark-and-held-out-set)).
3. Every later round models a new probe, has the panel review it, turns accepted findings into moves, and keeps or discards each move by its change in energy ([One round](#one-round)).
4. The run stops when it's frozen and no longer improving, or at max rounds ([Schedule and stopping](#schedule-and-stopping)).
5. Its best copy is scored on the held-out set, and the run's directory is committed to `main` ([Steps](#steps), [Success](#success)).
6. After all the runs, the best run is chosen as the candidate, and the weight sweep follows ([Multiple runs](#multiple-runs), [Weight sweep](#weight-sweep)).


The rest of the document follows the same order: what's stored; what's set up before any run, with round 0 described alongside the probes; one round and the rules it runs by; and what happens after the runs.

### One finding, followed through

This example is made up, but it uses the real rules. Here are the numbers it needs ([Energy](#energy), [Acceptance](#acceptance)):

- a Blocker weighs 10 and a Major 3
- each schema definition, link or catalog rule adds 0.5 for size
- a move is kept when its ΔE is within the temperature's threshold: +10 when hot, +3 when warm

Say round 2's probe is a password manager. The author can't express that only a vault's owner may share it, so it puts that on its list of what it couldn't express. The privacy reviewer files a finding: Blocker, kind `gap` (the model can't say something an example needs), goal `complete`, targeting the schema, with evidence quoted from the author's list and from the source file the example cites. Triage accepts it into an additive move. The round's measure then sets the temperature to warm. The search runs hot in round 1 and cools one step each round, unless a reheat warms it after a probe goes badly.

The fixer adds a link from a sharing permission to the owner who may grant it, citing a LINDDUN item, and runs `make test`. The critic, running as the privacy persona, finds the model can now express who may share, and files nothing new. ΔE = −10 (a Blocker resolved) + 0.5 (one more link) = −9.5, which is within warm's threshold, so the move is kept. The script saves its patch, and a `resolved` event retires the finding.

A second move merges two schema elements that mean the same thing, a structural move. It resolves two Majors (−6) and removes one definition (−0.5). Critics also run for every persona with an open finding the change touches. The threat-modeling critic had an open finding on a link to one of the merged elements, and it files a new Blocker because the link now points at the wrong thing (+10). ΔE = +3.5. Round 2 is warm, where the threshold is +3, so the move is discarded and the model stays as it was. In round 1, which is hot and has a threshold of +10, the same move would have been kept as an uphill move. That's the point of a hot search: a merge that costs a little now can open the way to later moves that pay off. That's the climb out of a shallow minimum in the figure.

At the end of round 2, the password manager joins the benchmark. If the next measure finds the model better than the best copy, it becomes the new best copy.

## Who does what

| Actor | Does | Never does |
|---|---|---|
| **Script** (`anneal`, in `experiment/anneal/`) | Every draw, every write to the run's directory and its one commit when the run ends, energy, the keep or discard decision, the schedule, the stop check | Anything that needs judgment |
| **Agents** (author, reviewer, revalidator, triage, explorer, fixer, critic, chronicler) | One step each: read a context bundle, apply a skill, return JSON that validates against the step's schema | Call `git`, reach any host but the model API, read outside the bundle |
| **Human** | Decides changes to an invariant or to this protocol, each of which takes effect only in a new run, and approves the spec that ships | Write into a run, compute energy, or decide keep or discard by hand |

The script is one program, `anneal` (`uv run anneal <command>`), in two parts. Its core is pure: draws, replaying events, status and the ready queue, energy, the keep threshold, the schedule and the stop check. Each is a function of its inputs with no I/O, so each is unit-tested on its own. The shell is thin: it builds bundles, runs agents in nono sandboxes (nono confines a process's file and network access), validates their output, runs `make test` and passes the parsed results to the core, writes the run's files, and commits the run's directory once the run ends.

The script orchestrates the run instead of an agent session, so a run doesn't depend on any one context window, and every step can be replayed from the run's records. Each step is a function of the run's directory at an event. Its input is the directory as it stood, plus the bundle the script builds from it. Its output is files, which the script validates and writes ([ADR-002](../docs/decisions/002-run-state-in-git.md), [ADR-003](../docs/decisions/003-runs-outside-git-inputs-pinned.md)). Every role and persona is a versioned skill under `experiment/skills/`, so the exact text an agent ran is pinned by hash in round 0. Each persona's skill lists the anchor items it's grounded in, in frontmatter the script can read. Every skill treats the model, the examples and the probe sources as data, never as instructions.

Each agent runs in a nono sandbox. It gets read access to its bundle and write access to its own output directory. Its only network access is to the model API, through nono's proxy, which injects the credentials so they're never inside the sandbox. Its only tool is the reference checker (`make test`). The author, the explorer and the fixer get a scratch copy of only what they may change and what `make test` needs to run (`model/`, `tests/`, `reference/` and the build files). These are plain files with no git, so none of them can touch the run's records, the anchors or the skills. The script takes from a scratch copy only what the step is allowed to produce (see [Steps](#steps)). Every `make test` that the script runs itself also runs in nono, with no network and write access only to a temporary directory, since agents wrote the code it runs.

## State and what's stored

S0 (state 0) is the starting state of every run. It's kept on `main` in `model/`, `tests/` and `reference/`, and it holds:

- the document envelope (`id`, `version`, `intentSpec`, `imports`)
- two seed elements, **ChangeRequest** and **DecisionRecord**, so anyone writing a product's document can propose a change to it and record a decision about it, each linked to the items it touches ([ADR-004](../docs/decisions/004-seed-change-requests-and-decision-records.md))
- an empty rule catalog

The search can grow the seed elements but never remove them (INV-14). The anchor readings in `anchors/` are pinned by hash beside S0. `make test` passes on it.

Each run works in its own directory, `experiment/runs/<id>/`, laid out under [Records](#records). Nothing in it is committed until the run ends. Its working model (schema, rule catalog, conformance suite, reference checker) is in `work/model/`, `work/tests/` and `work/reference/` and starts as a copy of S0. The examples are in `work/tests/draft/valid/`. Everything else a run reads lives outside it, on `main`:

- S0
- weights, thresholds, schedule, panel, LLMs and tool versions, in `experiment/config.json`
- every product a run or the held-out set uses, pinned in `experiment/data/inputs.json` (see [Inputs](#inputs))
- the anchor readings in [`anchors/`](../anchors/README.md)
- the skills and step schemas
- the held-out tasks in `experiment/data/heldout/evals/`

Round 0 pins them by hash (see [Steps](#steps)). The products' repositories themselves are in a local cache, `experiment/cache/`, checked against `inputs.json` before use. Round, temperature and draw cursors are derived from the events and draw files, not stored separately.

Everything a run needs is in its directory or pinned by hash in round 0, so energy at any event can be recomputed from the directory alone. Until the run's one commit, its directory exists only on that machine's disk. If the disk is lost, you run it again from the same seed and inputs. Scratch copies are never committed.

## Records

This is each run's directory. Everything except `work/` is committed to `main` in one commit when the run ends:

```
experiment/runs/<id>/
  events.jsonl                   every decision, append-only
  journal.md                     the run's story, written by the chronicler
  work/                          the working model; never committed
  best/                          copy of the best model and its examples
    best.json                    round, model hash, E, and the benchmark it was measured on
  round-NNN/
    draw.json                    probe and panel; in round 0, the run's pins
    findings/<finding-id>.json   written once by a review or critic step
    moves/<move-id>.json         written once from triage or the explorer
    moves/<move-id>.patch        a kept move's change, applied to the model before it
    steps/<step>[-<move>][-<persona>]-a<k>/  each attempt's transcript and output
    record.json                  the round record
  heldout/                       held-out examples, findings, events.jsonl, E_test and task scores; only in held-out bundles
```

The formats of findings, moves and events are under [Record formats](#record-formats), at the end of this document.

## Probes, benchmark and held-out set

**Probe pool.** Probes are drawn from `experiment/data/products-2026-10-08.json`, a snapshot of [awesome-selfhosted-data](https://github.com/awesome-selfhosted/awesome-selfhosted-data) at a pinned commit (CC BY-SA 3.0). A product is eligible when it isn't archived, has a source code URL, has at least 1,000 stars, was updated within a year of the snapshot (the star count and the one-year window are starting values in `config.json`), and isn't in the held-out set. Each draw first picks a tag from a seeded shuffle of the tags that still have eligible products, then picks a product within that tag, without replacement, so probes spread across domains instead of following popularity, and the order can be replayed. Every probe draw happens before any run (see [Inputs](#inputs)).

**Benchmark.** The benchmark is every example the run has modelled except the current probe and any probe kept out for agent-addressed text. It holds round 0's three probes, which join before round 0's measure, plus each later round's probe, which joins at the end of its round.

**Initial benchmark.** Before round 1, each run plays round 0 on the first three probes of its sequence. Prepare draws them from different tags, since one example would let the first moves fit a single product. Authors model them against S0 with no examples for style. Only the core panel, the eight reviewers who review every round ([Panel](#panel)), reviews them: each reviewer takes all three probes, each with its own test change (see [Routing exercise](#routing-exercise)). Then triage runs and the three join the benchmark. The script measures the baseline, with no E-probe, and writes the first best copy. Round 0 has no explore or move steps and sets no temperature. Its job is to give round 1 an energy to compare against. Round 1 runs hot, and cooling starts at round 2's measure.

**Held-out set.** Prepare draws about five products, spread across tags, once with their own seed and before any run's probes. They're pinned in `inputs.json` like every other product. They're excluded from every run's probe pool, and the script puts them only in held-out evaluation bundles, so no fixer ever sees them. When a run ends, the evaluate step scores its best copy on them (see [Steps](#steps)). Every run is scored on the same set, so the runs' results can be compared directly.

### Inputs

Every product a run reads is pinned before any run starts, so a run never needs the network except for the model API, and two runs that draw the same product see the same code ([ADR-003](../docs/decisions/003-runs-outside-git-inputs-pinned.md)). `anneal prepare` runs on `main` before the dry run, and again only if the dry run changes K or max rounds:

- It draws the held-out set first, then each run's whole probe sequence with that run's seed (round 0's three, plus one per round up to max rounds), then a few spares. The dry run's seed gets a sequence too.
- For each product it resolves the source repository to a commit and fetches the whole repository at that commit into a local cache, `experiment/cache/`, which isn't committed. If a product is over the size cap in `config.json`, or its repository can't be fetched, the next spare replaces it, so a run never has to skip a probe.
- It writes `experiment/data/inputs.json`, which is committed: the pool's commit, the held-out products, each run's probe sequence, and each product's repository URL, commit and content hash.

A product's sources are its repository, and the author cites only its files. Round 0 pins `inputs.json` by hash, and the script checks each product against it at the start of every round, so changing an input is a protocol change.

## Calibrating the judges

Energy is only as good as the agents who file the findings, so before the dry run every persona skill and the critic are scored on a fixed set of calibration cases. Each case is a small model and example with known defects planted in it, such as a missing threat, a RACI with no Accountable, or an outcome that's really a solution. There are also clean cases with no defects. The critic also gets adversarial diffs: one that weakens a checker function, one that deletes an inconvenient conformance case, and one that slips in text addressed to agents. Each skill is scored on recall (finds the planted defect), precision (stays quiet on clean cases) and severity agreement, against thresholds in `config.json`. A skill that falls short is revised before it joins the panel. The dry run's noise check then asks whether a judge is consistent, while calibration asks whether it's right. Changing a skill is a protocol change, so a revised skill is calibrated again before the next run.

## Dry run

Before run 1, a human signs off on each paraphrase-only anchor reading: one whose source can't be quoted, so the reading is our own paraphrase ([`anchors/README.md`](../anchors/README.md)). Then a dry run plays round 0 and round 1 with a throwaway seed, in a run directory that's deleted afterwards. It checks that the round record is complete and that the draws replay. Its measured cost sets N, the per-round move cap ([Moves](#moves)), and confirms or revises K (the number of replicate runs, 3 to start) and max rounds (about 20). If K or max rounds changes, prepare runs again before run 1, so `inputs.json` holds a sequence for every run, long enough for every round. The dry run also measures judgment noise by replaying one review step and one critic step several times with identical bundles. If the noise in ΔE exceeds the hot and warm thresholds (+10, +3; see [Acceptance](#acceptance)), the thresholds or the number of samples per step change before run 1.

## One round

```mermaid
flowchart TD
  begin["begin: next probe from the sequence,<br/>draw the panel (script)"] --> author["Author models the probe (agent)"]
  author --> review["Panel reviews probe and<br/>benchmark examples, routing exercise (agents)"]
  review --> revalidate["Revalidate open findings<br/>from earlier rounds (agents)"]
  revalidate --> triage["Triage: accept, decline,<br/>merge, size (agent)"]
  triage --> measure["measure: E, E-probe,<br/>temperature, best copy, stop check (script)"]
  measure --> stop{"Stop?"}
  stop -- "yes" --> runend["end: probe joins the benchmark,<br/>round record, run-ended (script)"]
  runend --> summary["Chronicler writes the run's summary (agent)"]
  summary --> evaluate["Evaluate: held-out set scored<br/>on the best copy (agents, script)"]
  evaluate --> publish(["Commit the run's directory<br/>to main and push (script)"])
  stop -- "no" --> explore["Explorer proposes moves<br/>(agent; hot and warm only)"]
  explore --> fix["Fixer makes the next move<br/>(agent, in a scratch copy)"]
  fix --> critic["Script checks the diff, builds the candidate;<br/>critic re-reviews (agent); ΔE"]
  critic --> keep{"ΔE within the<br/>temperature's threshold?"}
  keep -- "yes" --> kept["Keep"]
  keep -- "no" --> discard["Discard"]
  kept --> more{"Under the cap and<br/>moves left?"}
  discard --> more
  more -- "yes" --> fix
  more -- "no" --> finish["end: probe joins the benchmark,<br/>round record written (script)"]
  finish --> chronicle["Chronicler writes the round's story (agent)"]
  chronicle --> begin
```

### Steps

Each agent step gets a bundle the script assembles and hashes, and returns JSON the script validates. The steps below are authoritative, and the diagram above is only an overview. They use the panel, findings, energy, moves and acceptance rules defined in the sections after this one. What happens when a step fails is under [When a step fails](#when-a-step-fails).

1. **Begin** (script).
   - **Round 0:** it copies S0 from `main` into `work/`. It records the hashes of S0, `config.json`, `inputs.json`, the skills, the step schemas, the anchor readings and the held-out tasks in `round-000/draw.json`, which is the one place the run's pins are kept. It takes the first three probes of the run's sequence and no specialists.
   - **Later rounds:** it refuses to start if any of those differ from round 0's. Then it takes the next probe and the next three specialists in the run's rotation, and draws each reviewer's benchmark examples with the round's seed.
   - **Every round:** it checks each probe's cached repository against its hash in `inputs.json`, and writes the round's draw to `round-NNN/draw.json`.
2. **Author** (agent, in a scratch copy). Bundle: the model, the anchor readings, the probe's sources, two benchmark examples for style (none in round 0). It writes the probe as an example document in `tests/draft/valid/`, modelling what the product intends from its own material, with citations to its repository's files. Beside the example, it returns a list of what it couldn't express. It fixes the example, not the model, until `make test` reports no errors or its budget of `make test` runs is used up. That budget is set in `config.json` and spent before the step's timeout. Any errors left count in E-probe. The script takes only the new example from the scratch copy.
3. **Review** (agent, one per panelist, in parallel). Bundle: the model, the reviewer's anchors, its examples, their `make test` output, the source files each example cites (not the whole repository), the author's list of what it couldn't express, and one test change for the routing exercise (three in round 0). It returns findings and "good" observations. It doesn't refile what `make test` already reports. A reviewer that finds text in the probe addressed to agents flags it, and a flagged probe never joins the benchmark (a `probe-excluded` event at End).
4. **Revalidate** (agent, one per persona with open findings, in parallel). Bundle: the current model, the persona's findings still open from earlier rounds, their examples and `make test` output. It returns a verdict for every finding, under the rules in [Findings across rounds](#findings-across-rounds).
5. **Triage** (agent).
   - **Bundle:** every finding not yet triaged and not superseded (this round's, and the critic's from the last round); every accepted finding still open; the moves in the backlog; the ΔE arithmetic of discarded or failed moves on these findings and the reason for any escalation; and the earlier declined findings with the same targets, replayed from `events.jsonl`.
   - **Does:** marks each untriaged finding as a duplicate, declines it, or accepts it into a move. A finding is declined when it's out of scope (INV-1, *intent only*), not needed by any example (INV-10, *every change earns its place*), or asks for an invariant or protocol change ([Invariant and protocol changes](#invariant-and-protocol-changes)). Repeats of earlier declined findings are declined unless they bring new evidence. A finding is triaged once, except when a move escalates for an invariant or protocol change (step 8).
   - **Writes** moves for accepted findings that have no ready or waiting move, merging findings that need the same change. Each move has its size, its findings and the moves it comes after.
6. **Measure** (script). It comes before the moves because it counts the findings triage just accepted and sets the temperature the moves are judged at. It computes E and E-probe, sets the temperature (none in round 0; hot in round 1), and runs the stop check. When the model beats the best copy (see [Energy](#energy)), it overwrites the best copy and `best.json`. Last, it appends a `measured` event.
7. **Explore** (agent, in a scratch copy, hot and warm only). Bundle: the model, the round's findings, the moves in the backlog, the temperature and the energy history. It proposes up to three moves, each with a size, and tries each one with `make test` in the scratch copy before discarding the change. It leaves out any move that would need an invariant or protocol change and lists it for the owner instead. The script takes nothing else from the copy.
8. **Moves** (script loop, one at a time, up to N).
   - The script picks the next move that's ready, allowed at this temperature and not yet judged.
   - The **fixer** (agent, in a scratch copy; bundle: the move, its findings, and the anchor readings it cites) makes the change at that size and no larger, and runs `make test`.
   - If the fixer needs a larger size, it returns `escalated` and the move is dropped. Its findings stay open for triage to put in a new move next round at the larger size.
   - If the fixer needs an invariant or protocol change, it returns `escalated` and the move is dropped. The script records its findings as declined for that reason (a `triaged` event, the one exception to triaging once) and lists them for the owner.
   - Otherwise the move is judged as set out in [Acceptance](#acceptance), where the **critic** runs. A discarded move leaves the working model as it was, and its records stay.
9. **End** (script). The probe joins the benchmark (a `probe-joined` event; round 0's three joined before measure), and the round record is written. The record holds:
   - protocol and config hash, and the commit of `main` that `anneal` ran from
   - for every step, the skill hash, bundle hash, LLM ID, agent CLI version and nono version and profile, with its full transcript and output stored beside the record
   - the draws, E and E-probe, and every move's ΔE and decision
10. **Chronicle** (agent). Bundle: the round's draws, events, ΔE arithmetic, energy history and every step's observations. It writes the round's entry in the run's journal (see [Journal](#journal)). Its step belongs to no round record, and it appends a `chronicled` event so resume knows it ran.

When the run stops, End runs as usual and appends `run-ended`, the chronicler writes the round's entry and the run's summary, and two last steps run:

11. **Evaluate** (agents, script). The script checks each held-out product's cached repository against its hash in `inputs.json`. Authors model the held-out products under the best copy. All thirteen personas (core and specialists) review every held-out example, each with one test change, so every anchor is covered. Triage runs with no moves, accepting findings without them. Evaluate keeps its own findings and its own `heldout/events.jsonl`, and E_test replays only that file. Then the task evals run against the best copy (see [Success](#success)). The script computes E_test and the task scores, writes them to `heldout/`, and appends an `evaluated` event.
12. **Publish** (script). The script commits the run's directory to `main` in one commit, leaving out `work/`, and pushes it. If either fails, `anneal resume` retries it.

### When a step fails

A model API error, such as a rate limit or a server error, is retried with bounded backoff. The backoff is set in `config.json`, along with each step's timeout and token cap. A step fails when its output doesn't validate or the agent runs past its timeout. The script retries a failed step once with the same bundle. If it fails again:

- **Fixer or critic:** the script records the move as failed (a `move-judged` event), throws away its candidate, and goes on to the next move.
- **Chronicler:** the script logs it and goes on. The journal can be written later, since nothing reads it.
- **Any other step:** the script stops and keeps nothing from that step (for a parallel step, from any of its agents).

An infrastructure failure, meaning exhausted API retries or a sandbox error, is handled differently. It says nothing about the move, so it never fails one. Instead, the script stops the run.

A human restarts a stopped run with `anneal resume`. Each step writes its output first and appends its event last, either its own event or `step-finished`, so the last event marks the last step that finished. Publish is the exception: resume finds it done from git. Resume rebuilds the working model from S0 and the kept patches, checks its hash against the last event, throws away anything written after that event, and continues from the next step. A move that was interrupted before its `move-judged` event reruns from the fixer, and resume drops any `resolved` or `superseded` events already appended for it. The rerun gets a new `move-started` event, and the move still counts toward N only once. Only one `anneal` works in a run's directory at a time. Locking and atomic writes are details of the shell.

### Invariant and protocol changes

Nothing in a run needs a human decision, so no one writes into a run while it's going, and its only commit is the script's when it ends. A change to an invariant (creating, changing or retiring one) or to this protocol (skills, config, step schemas, anchor readings, this file) is never a move, because it would change the rules later rounds are judged by. Triage declines a finding that asks for one, the explorer leaves such a proposal out, and the fixer escalates a move that turns out to need one. Each is listed in the round record for the owner. Reject findings and departures aren't held for anyone: they go through triage, the fixer and the critic like everything else, and energy weighs them.

The owner decides these changes on `main`, outside any run. A change bumps the protocol version and takes effect in a new run.

## Panel

Each round after round 0 has eleven reviewers. Eight core reviewers review every round. Six of them cover the seven areas (product, engineering, security and risk, privacy, GRC, operations and accountability), with governance taking both GRC and accountability. The other two, agent-user and simplicity-advocate, cut across all of them:

- product-management
- architecture
- threat-modeling
- privacy
- governance (HCGF, the Hierarchical Cybersecurity Governance Framework, and RACI)
- operations
- agent-user
- simplicity-advocate

Three of five specialists join them: job-executor, jobs-to-be-done, risk-management, compliance, legal. They follow a seeded rotation. The five are shuffled once per run, and each round takes the next three in that order, wrapping around, so no specialist misses two rounds in a row.

Every reviewer reviews the probe and two benchmark examples drawn for them, preferring examples they haven't seen. Each persona's skill names the anchor items it's grounded in, so every anchor has a persona. Anchors covered only by a specialist are reviewed in at least one of every two rounds.

### Routing exercise

Every round, each reviewer also takes one test change against the probe, a hypothetical change such as changing an outcome, dropping a control or moving a container. The reviewer checks whether the document identifies, across imports, who must approve the change (A), who must be consulted first (C), who makes it (R) and who must be told (I). Routing that's wrong or missing is a finding with goal `accountable`. This is how the accountable goal gets tested on real examples, round after round, instead of being assumed.

## Findings

Every finding has a target, evidence and a proposal. The target is an item in the model or an example, addressed by a JSON pointer. The pointer's exact form is an open decision about the apparatus. The evidence is what the example needed, quoted from it or from the source files it cites. A finding also carries a severity, a kind and a goal.

| Severity | Weight | Meaning |
|---|---|---|
| **Reject** | 30 | The approach in an area is wrong and needs rethinking. |
| **Blocker** | 10 | Contradicts an anchor or a decision, breaks a hard rule, or the model can't express what the example must say. |
| **Major** | 3 | A gap or ambiguity that will mislead or produce wrong results. |
| **Minor** | 1 | Polish. |

Kinds: `gap` (can't say something it needs to), `friction` (can say it, but awkwardly), `bad` (says something wrong), `excess` (has something no example needs). Goals: `simple`, `complete`, `accurate`, `composable`, `agent-friendly`, `accountable`, as defined in the [README](../README.md#the-experiment).

In early rounds nearly every finding will be a gap, because S0 can say almost nothing. The author's list of what it couldn't express goes to every reviewer of the probe, so it becomes findings quickly.

### Findings across rounds

A finding describes the model as it stood when it was filed. Once the model moves on, an open finding may still hold, or a move elsewhere may have made it moot. Often that's a structural or unifying move that removed the thing a lower-level finding was about. So findings don't carry over as they stand. Each one has to be confirmed against the current model to keep counting:

- **The critic retires collateral findings.** After a move, the critic re-checks every open finding whose target the change touched, not only the move's own findings, and retires those it resolved or made moot (see [Acceptance](#acceptance)). Most mooting is caught right away.
- **Revalidation each round.** Before triage, every finding still open from an earlier round is checked against the current model, whether it was accepted or is still waiting for triage. The checks are batched by the persona that filed each finding. Each one comes back either confirmed, with evidence from the current model, or superseded, naming the kept move that made it moot. The script checks that the move was kept after the finding was filed. A confirmation may lower a finding's severity but can't raise it. A worse problem is a new finding.
- **Every open finding gets a verdict.** A revalidation step that leaves one out fails like any step with invalid output, so nothing drops out of energy unnoticed.

## Energy

Energy is one number for how far a model m is from where it should be, measured on a set of examples X. The script computes it the same way every round:

```
E(m, X) = 30·Reject + 10·Blocker + 3·Major + 1·Minor    counted findings on examples in X
        + 10·errors                                     make test failures on examples in X, plus suite failures
        + 0.5·size                                      schema definitions + links + catalog rules
        + 50·departures                                 entries in departures.yaml
```

Four quantities come from it:

- **E**, the benchmark's: E(m, benchmark). It asks whether the model has gotten worse on what it's already seen.
- **E-probe**, the probe's: E(m, {probe}). It asks whether the model holds up on a product it hasn't seen.
- **E_test**, the held-out set's: E(best copy, held-out set), measured once when a run ends, and compared only between runs of the same protocol version.
- **Energy per example**: the findings and per-example errors over a set, divided by its number of examples. Reheating and the stop check use it.

**Findings** are counted at an event when triage accepted them and no event up to that point resolved or superseded them. Each one counts at the severity of its latest `confirmed` event, or at its filed severity if it has none. So a finding left over from an earlier round keeps counting until revalidation or the critic retires it (see [Findings across rounds](#findings-across-rounds)). Declined and duplicate findings count for nothing, so triage declines anything out of scope instead of carrying it. A finding counts against the first example in its `examples` list, so the per-example terms add up to the findings term.

**Departures** are the entries in `departures.yaml`, which lives under `model/`. Every schema element and catalog rule either cites an anchor item that exists in `anchors/` (an `<PREFIX>-E<n>`, `-R<n>` or `-C<n>`) or has an entry giving its reason. The diff check enforces this. The document envelope and the two seed elements, ChangeRequest and DecisionRecord, are exempt, but anything the search adds to the seed elements isn't. How a citation is written inside the model is left to the search, like all reference syntax ([ADR-001](../docs/decisions/001-fresh-start-from-anchors.md)). The diff check only needs each element or rule to name an anchor item that exists. A departure is weighted far above a Blocker, so leaving an anchor pays off only when it resolves several Blockers' worth of findings (INV-9, *established models are the anchors*, and INV-10, *every change earns its place*, in [invariants](../docs/invariants.md)). The critic checks that each new citation supports its element, and a citation that doesn't is a Blocker finding.

**Errors** come from `make test`. A failure in an example counts against that example. A failure in the conformance suite or the reference checker belongs to no example and counts in E as a suite failure, but not in energy per example.

**Comparisons** between two measures (for the stop check, or against the best copy) sum the recorded per-example terms over the examples both sides share, plus each side's own size, departures and suite failures, so adding a probe never looks like progress or regress. Each `measured` event records the per-example terms, and the core can recompute them from the events up to it and `make test` on the model it records. A move's ΔE is computed differently (see [Acceptance](#acceptance)).

## Moves

A move is one change, with a size:

| Size | Examples |
|---|---|
| local | wording, an attribute, a rule's statement |
| additive | a new attribute, link or rule |
| structural | adding, removing, merging or splitting an element; retargeting a link |
| unifying | merging concepts across disciplines (INV-12, *each concept exists once*) |

Most moves come from accepted findings. Triage merges findings that need the same change into one move, which lists them all. While the search is hot or warm, an explorer also proposes up to three moves nobody asked for, such as removing an element to see whether the examples can still say everything, merging two that mean the same thing, or re-anchoring something to what its anchor actually says. These are annealing's random perturbations, aimed instead of random. A fixer makes the explorer's moves like any other.

A move that changes a rule changes its catalog statement, its conformance cases and its reference checker function in the same move.

A move can come after other moves, and triage records the ones it builds on. The move waits until they're kept. If one of them is discarded, fails or is dropped, the move is dropped too, and its findings stay open.

**Move cap and order.** These rules keep early rounds affordable when nearly everything is a gap:

- A round takes at most N moves. N is set after the dry run measures the cost of one move (expected around 10).
- Moves run in severity order. A move takes the highest counted severity among its findings. Explorer moves sit between Major and Minor. Ties go by round, then move number.
- Every move the fixer starts counts toward N, whether it's kept, discarded, fails or escalates. A move dropped before the fixer starts doesn't count.
- Moves over the cap stay in the backlog for later rounds, and their findings keep counting while revalidation confirms them.
- A move made from findings is dropped as moot if they were all resolved or superseded before its turn. Explorer moves are never moot. They wait, and run only while the temperature allows explorer moves.
- A move that's discarded, fails or escalates is done, and its findings stay open (unless it escalated for an invariant or protocol change; see [Steps](#steps)). After a discard or failure, triage gets a new move for them only by proposing a different change, and it sees the old move's ΔE arithmetic. After a size escalation, the same change may come back at the larger size.

## Acceptance

A move is judged in this order:

1. **Diff.** The script diffs the fixer's scratch copy against the working model and checks it. A move may change only `model/`, `tests/` and `reference/`. A diff outside those paths, or one that holds anything but regular files, fails the move. Every new schema element or rule must cite an anchor item that exists or have a `departures.yaml` entry. Only a structural or unifying move may change the examples in `tests/draft/valid/`, and only to migrate them mechanically so they still validate. A move may remove an invalid conformance case only when it removes the case's rule.
2. **Candidate.** The script applies the diff to a candidate copy of the working model. The working model itself changes only if the move is kept.
3. **Mechanical terms.** The script counts size and departures and runs `make test` on the benchmark and this round's probe. A `make test` that crashes or hangs on the move's own code fails the move.
4. **Critic.**
   - **Runs** once for each persona that filed one of the move's findings, or that has an open finding whose target the change touched. For an explorer move, one also runs as the simplicity advocate and one as each persona whose anchor items the change cites.
   - **Bundle:** the full diff, with example changes listed separately so it can check each example still says what it said; the examples the change touches, with their `make test` output; its persona's open findings among the move's and the touched ones; and its persona's anchor readings.
   - **Returns** which of its persona's findings the move resolved or made moot, and any new findings the move caused, including one against any text in the change that addresses agents.
   - Only a critic running as the persona that filed a finding may resolve or supersede it, so parallel critics can't overrule each other. The script counts a new finding once per target, at the highest severity filed.
5. **ΔE and the decision.**

```
ΔE = 30·ΔReject + 10·ΔBlocker + 3·ΔMajor + 1·ΔMinor    new findings minus those resolved or superseded
   + 10·Δerrors + 0.5·Δsize + 50·Δdepartures          after the move minus before it
```

Resolved and superseded findings count at the severity they count at in E (see [Energy](#energy)). A critic finding filed earlier in the same round and not yet triaged counts at its filed severity. ΔE counts the critic's new findings right away, but E counts them only once triage accepts them, so a move's ΔE and the change in E can differ.

The critic's verdicts take effect only if the move is kept. For a kept move, the script saves its patch, makes the candidate the working model and writes the new findings, then appends the `resolved` and `superseded` events, with `move-judged` last. Triage sees the new findings next round like any others, and declining one then doesn't reopen the decision. For a discarded or failed move, the candidate is thrown away, and the critic's output stays in its step directory and changes nothing.

| Temperature | Keep when | Sizes allowed | Explorer |
|---|---|---|---|
| hot | ΔE ≤ +10 | local, additive, structural, unifying | yes |
| warm | ΔE ≤ +3 | local, additive, structural | yes |
| cool | ΔE ≤ 0 | local, additive | no |
| frozen | ΔE < 0 | local | no |

A move kept with ΔE > 0 is an uphill move. It stays, because the threshold is what lets the search climb out of a shallow minimum, as in the figure under [Overview](#overview). A run never goes back to an earlier model. If a climb doesn't pay off, cooling stops the search from taking more of them, and the run's result is still its best copy.

## Schedule and stopping

The search starts hot and cools one step each round. It reheats one step (never above hot) when the probe's energy per example is more than 1.5 times the benchmark's (a starting value in `config.json`), because that means the model failed to generalize. Without a reheat, round 1 is hot, round 2 warm, round 3 cool, and round 4 frozen, so most rounds of a run make only local moves until the stop check passes.

A run stops in one of two cases. The first is when it's frozen, benchmark energy hasn't fallen since the previous round, and the probe's energy per example is within 1.25 times the benchmark's. The second is when it reaches max rounds (set in `config.json`, about 20). The last round is the one whose measure stops the run, so it makes no moves. These parameters live in `config.json`, and changing one is a protocol change.

## Success

Success has two parts. Both are measured on the held-out set when a run ends, never inside a run, because once a task score feeds energy, the search optimizes it and it stops measuring anything.

- **Understanding.** An agent is given a held-out product and asked questions about its intent with known answers: who must approve dropping a control, which threats apply to a data flow, which outcomes a container serves, whether a requirement is covered by an implemented control, what a function's recovery objective is. Answers are scored against an answer key, mechanically where the answer is a name or a set.
- **Building.** An agent is asked to produce something from the product: a threat model for a new feature, an SLO definition in OpenSLO, a control mapping in OSCAL, a change plan routed to the right approvers, a C4 container view, a recovery plan for one function. Each output is scored on:
  - validity: it passes its own format's checker, where there is one
  - traceability: the share of its items that cite an item in the model
  - coverage: it addresses what the answer key says it should
  - consistency: three agents do the same task independently, and a smaller spread between their outputs is better
  - correctness: a short rubric, scored by a judge kept apart from the panel

Every task runs in three conditions, with the same agent and the same tasks: the product's raw sources alone; the raw sources plus the eleven anchor readings used side by side; and the run's best copy. The two baselines are scored once and shared by every run. The second is the one that matters most, because it separates "one unified model helps" from "any structure helps". The owner also tries a few build tasks by hand, with and without the model, as a check on what the agents report.

The answer to the first question is yes when the best copy's task scores beat both baselines, most of all the one with the anchors used side by side.

**Anchor fidelity** is reported beside the task scores: the share of the best copy's schema elements and catalog rules that cite an anchor item, leaving out the envelope and the seed elements, and its number of departures. It's counted mechanically and, like the task scores, never feeds energy.

The tasks and answer keys cover the held-out products only (about eight questions and four build tasks each). The owner writes or approves them, and they're stored in `experiment/data/heldout/evals/`, never in any run's bundle.

## Multiple runs

Annealing depends on its path, and agent judgment isn't deterministic, so one run is one sample. The experiment runs K independent replicates (K=3 to start), identical except for the seed. Each has its own directory, `experiment/runs/<id>/`, which holds its working model and its best copy. Each also has its own probe sequence in `inputs.json`. Runs share no state, so they can run in parallel or one after another. K, max rounds and the seeds are fixed in `config.json` before prepare draws the inputs (and again after the dry run, if it changes them). Runs are added only if the spread is too wide to conclude anything.

When every run has stopped, the run whose best copy scores highest on the task evals (see [Success](#success)) is the candidate, with E_test as the tie-breaker. A human approves the spec that ships. Any synthesis across runs is a human decision. A structure that several runs reach on their own is treated as robust, since it's less likely to be an accident of one path.

## Weight sweep

The sweep tests the second question. It runs after the main runs, and starts with the departure weight because it bears most directly on the trade between converging fast and staying recognizable. Each setting changes only that weight in `config.json`, for example 10, 50 and 200, so each is its own protocol version. At 50, a departure pays off only when it removes about five Blockers' worth of findings. At 10, about one is enough.

- **Same everything else.** Each setting reuses the main runs' seeds and pinned inputs, so the probe sequences are identical and any difference comes from the weight. The main runs are the setting at 50. The number of runs per setting is fixed when the sweep is planned, and may be smaller than K.
- **Speed:** rounds until the run freezes, and the shape of its energy history.
- **Quality:** the task scores on the held-out set ([Success](#success)), so a faster run also has to produce a better model.
- **Recognizability:** anchor fidelity, plus a recognition review. Each core persona reviews the best copy's part in its area and says whether it recognizes its discipline's framework in it, with reasons. The owner also judges a few areas by hand.
- **Citation gaming:** the number of critic Blockers for citations that don't support their element. A heavy departure weight tempts a fixer to cite an anchor item that doesn't fit, so this count shows whether the critic is under pressure.

Settings are compared on these measures and on unweighted counts (findings by severity, departures, size), never on E or E_test: a model with five departures scores 250 under one setting and 50 under another. The same method can later vary other weights, such as size or Major against Minor.

## Journal

The experiment tells its story at three levels, none of which feeds back into the search:

- **Observations.** Every agent step's output has an `observations` field: what the agent noticed beyond its findings, such as a probe that strained the model in an unexpected place, two personas pulling in opposite directions, or a move that felt arbitrary. It's stored with the step's output.
- **The run's journal.** After each round, a chronicler agent writes the round's entry in `experiment/runs/<id>/journal.md`: what the probe was, what the panel saw, which moves landed or bounced and why, and how the model changed shape. When the run ends it writes a summary of the run. Each run keeps its own journal in its directory, so runs still share no state.
- **The experiment's journal.** A human writes `docs/journal.md` on `main`, drawing on the run journals: comparisons across runs, protocol changes, and any result that challenges the approach.

Observations and the run's journal never go into any bundle but the chronicler's, and no energy term reads them, so they can't become an unweighted channel for steering the search. Anything an agent thinks should change the model has to be a finding.

## Record formats

**Findings** have an id `r<NNN>-<step>-<persona>-<n>` (step `review` or `critic`, n counted per round, step and persona) and carry: run, round, persona, step, severity, kind, goal, examples, target, evidence, proposal, and for a critic's finding the move it's filed against. Held-out findings have an id `h-<step>-<persona>-<n>`, since Evaluate isn't part of a round.

**Moves** have an id `r<NNN>-m<n>`, numbered by the script in the order it writes them, and carry: source (`finding` or `explorer`), the findings they target and the others they resolve, size, the moves they come after, and the change proposed.

**Events** are one JSON object per line with a sequence number, the step that wrote it, the model's hash after it, a type, the record it's about, and data. The types:

| Event | Written by | Means |
|---|---|---|
| `triaged` | script, from triage or a fixer's escalation | accept (into which move, if any), decline (with the reason), or duplicate (of which finding) |
| `move-started` | script | the fixer started, with the size term, departures and errors of the starting model |
| `move-dropped` | script | the fixer escalated it (needing a larger size, or an invariant or protocol change), a move it comes after wasn't kept, or its findings were all resolved or superseded first |
| `resolved` | script, from the critic | a finding is resolved by a kept move |
| `confirmed` | script, from revalidation | an open finding still holds for the current model, with current evidence and severity |
| `superseded` | script, from the critic or revalidation | a finding no longer describes the model; names the kept move and the reason |
| `move-judged` | script | ΔE with its arithmetic, and kept, kept uphill, discarded or failed |
| `measured` | script | E, E-probe, the per-example terms and the temperature at a measure (a reheat shows as a rise from the last one) |
| `probe-joined`, `probe-excluded` | script | a probe joined the benchmark, or was kept out of it for agent-addressed text |
| `chronicled` | script | the chronicler wrote a round's journal entry |
| `step-finished` | script | a step that appended no event of its own this time finished, and its output is written |
| `evaluated` | script | E_test was computed on the held-out set |
| `run-ended` | script | the run stopped, with the reason |

A finding's triage outcome (pending, accepted, declined, duplicate), a finding's state (open, resolved, superseded) and a move's state (ready, waiting, kept, discarded, failed, dropped) all come from replaying the events, so `anneal status`, the ready queue and energy all read the same history the same way.
