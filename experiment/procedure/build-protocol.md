# Build protocol

- **Protocol version:** 4.0.0 (recorded as `protocol_version` in `experiment/materials/config.json`)
- **Status:** draft, awaiting human approval
- **Decisions:** [ADR-001](../../docs/decisions/001-fresh-start-from-anchors.md), [ADR-002](../../docs/decisions/002-run-state-in-git.md), [ADR-003](../../docs/decisions/003-runs-outside-git-inputs-pinned.md), [ADR-008](../../docs/decisions/008-plain-threshold-annealing.md), [ADR-011](../../docs/decisions/011-empty-s0.md), [ADR-012](../../docs/decisions/012-architect-chooses-the-step.md), and the parts of [ADR-005](../../docs/decisions/005-change-and-decision-anchors.md) and [ADR-007](../../docs/decisions/007-findings-last-one-round.md) that ADR-008 keeps
- **Scope:** step 1 of the [experiment's](../experiment.md#procedure) procedure: how `anneal`, the program that runs the search, builds the model. A change to this document takes effect only in a new run (see [Invariant and protocol changes](#invariant-and-protocol-changes)).

## Purpose

This protocol builds one unified model of product intent, starting from established models alone. It tests nothing. That the search ends with one unified model isn't in question: it does by construction. A run's final energy says the panel is satisfied with the model, not that the model is any use. Whether it's any use is the question of the [experiment](../experiment.md), which takes the models this protocol builds as its materials. Nothing this protocol measures counts as evidence for the experiment's hypothesis.

Product intent is what a product is meant to be, never what's observed at runtime. This is INV-1, *intent only*, the first of the project's [invariants](../../docs/invariants.md). The model is one data model for it across product management, engineering, security, privacy, governance, risk and compliance, and operations. It has four parts. Three of them make up the published spec: a JSON Schema that fixes the syntax, a rule catalog that states the semantic rules, and a conformance suite of valid and invalid cases that pins both down. The fourth is a reference checker that runs the rules. It stays in this repository and is never released.

## Words this document uses

- **Model**: what the search builds, with the four parts above, all run with `make test`. On its own, "model" always means this. The established frameworks are "anchors", and the language models agents run on are "LLMs".
- **State**: the model at one point in the run. The loop's `s`.
- **S0**: the state every run starts from: an empty schema and an empty rule catalog ([Starting state](#starting-state)).
- **Anchor**: an established, published framework from one discipline, read into numbered items in [`experiment/materials/anchors/`](../materials/anchors/README.md) ([Anchors](#anchors)).
- **Persona**: a reviewer's discipline role, written as a skill under `experiment/materials/skills/`, that carries the anchors it speaks for, if any. The **panel** is the fixed set of personas that reviews every measurement ([Panel](#panel)).
- **Write-up**: one product's intent document, written in the model's format by an author agent.
- **Measurement**: one sample of a state's energy: products drawn at random, written up under the state, and reviewed by the panel ([Measure](#measure)).
- **Finding**: a problem a persona files against the state, with a severity: Reject, Blocker, Major or Minor ([Findings](#findings)).
- **Energy**, E: one number for how bad a state is, lower being better: its weighted findings plus its size. **ΔE** is E(neighbour) − E(current).
- **Temperature**, T: the most a neighbour may raise energy and still be kept. It falls with every measured step, and the run ends when it reaches T_min ([Schedule](#schedule)).
- **Step**: one try at a neighbour: the architect chooses findings and plans a change, the fixer builds it, the neighbour is measured, kept or discarded. A step that fails before measuring is recorded but doesn't count ([Neighbour](#neighbour)). A **measured step** is one that measured its neighbour.
- **Architect**: the agent role that decides what a step does: which findings it takes on and the one change that resolves them, written as a **brief** ([Neighbour](#neighbour)).
- **Checker**: the agent role in which a filing persona reviews a brief for its findings, and then judges whether a fix resolved them; each judgment is one call ([Neighbour](#neighbour)). The code that runs the rules is always called the **reference checker**, and its parts **checker functions**.
- **Call**: one run of one agent on one bundle. "Step" always means a step of the loop, never an agent call.
- **Chronicler**: the agent that writes the run's journal ([Journal](#journal)).
- **Owner**: the human who decides changes to an invariant or to this protocol ([Who does what](#who-does-what)).
- **Run**: one search from S0 until it stops: frozen, stuck or with no findings left ([Stopping](#stopping)). Its **output** is the better of the state it ends on and its lowest-E state, re-measured ([Output](#output)). The protocol runs K **replicates**, each with its own **random seed**.
- **Event**: one line in the run's append-only log, `events.jsonl`. Every decision is an event, and the run's state is rebuilt by replaying them ([Records](#records)).

## The algorithm

The method is simulated annealing with threshold accepting, as close to the textbook loop as the cost of a measurement allows:

```
s = S0
E(s), F(s) = measure(s)
j = 0                                       # measured steps
fails = remeasures = 0
best, E_best, since_best = s, E(s), 0       # the kept state with the lowest E
While F(s) is not empty:
    T = temperature(j)
    If T ≤ T_min: stop (frozen)             # the schedule has run out
    b = plan(s, F(s))                       # architect's brief, reviewed by the filing personas
    s' = fix(s, b)                          # fixer builds b; architect and checkers judge; up to A attempts
    If b takes on nothing or the fix failed:  # s' is discarded; the step doesn't count
        fails = fails + 1
        If fails = X:
            If remeasures = R: stop (stuck)
            E(s), F(s) = measure(s)         # fresh findings for the same s
            remeasures, fails = remeasures + 1, 0
        continue
    j = j + 1
    fails = remeasures = 0
    E(s'), F(s') = measure(s')
    If E(s') − E(s) ≤ T:
        s, E(s), F(s) = s', E(s'), F(s')    # the old findings are dropped
    If s' was kept and E(s') < E_best:
        best, E_best, since_best = s', E(s'), 0
    Else:
        since_best = since_best + 1
        If since_best = M: stop (frozen)
Output: whichever of s and best has the lower mean E over k fresh measurements each
```

Each name has one section that says what it means here:

| In the loop | Here | Section |
|---|---|---|
| `s`, `S0` | the model, and the empty model every run starts from | [Starting state](#starting-state) |
| `measure(s)` | random products, one author each, then the panel's findings | [Measure](#measure) |
| `E(s)`, `F(s)` | the state's energy, and the findings it came from | [Energy](#energy) |
| `temperature(j)` | T falls by a fixed factor each measured step, and the run ends when it reaches T_min | [Schedule](#schedule) |
| `plan(s, F(s))` | the architect chooses the findings a step takes on and writes one change for them, a brief; the filing personas review it | [Neighbour](#neighbour) |
| `fix(s, b)` | the fixer builds the brief until the architect and each filing persona accept it, in at most A attempts | [Neighbour](#neighbour) |
| `X`, `R` | failed steps before a re-measurement, and re-measurements before the run is stuck | [Neighbour](#neighbour) |
| `E(s') − E(s) ≤ T` | the keep rule | [Acceptance](#acceptance) |
| Output | the run's output: the final state or the lowest-E state, whichever re-measures lower | [Output](#output) |
| frozen, stuck, empty F(s) | the stops: T reaches T_min or M measured steps pass with no new lowest E, no fix possible even after fresh findings, or nothing left to fix | [Stopping](#stopping) |

The starting value of every letter is in [Parameters](#parameters).

While T is high, the search keeps some neighbours that are worse, so it can climb out of a shallow minimum. As T falls it keeps fewer, until it keeps almost only improvements.

![A cost curve with a shallow local minimum and a deeper global minimum.](../../docs/minima.svg)

Four things differ from the textbook:

- **Neighbours are aimed.** A neighbour fixes findings the panel filed against the current state, rather than making a random edit.
- **Neighbours are chosen, not drawn.** The architect decides which findings a step takes on and how one change resolves them, from a view of the whole model, so each step moves the model toward one design rather than patching findings one by one ([ADR-012](../../docs/decisions/012-architect-chooses-the-step.md)). The search's randomness comes from the product draws and the agents' own variation.
- **Acceptance is a threshold.** A worse neighbour is kept whenever ΔE ≤ T, with no random draw. This is threshold accepting, annealing's deterministic form ([Acceptance](#acceptance)).
- **E is sampled.** Each measurement reviews the state on products drawn at random, so two measurements of the same state differ. The noise is accepted, and the number of products per measurement is chosen to keep it small ([Measure](#measure)).

## Anchors

An anchor is an established, published model from one discipline: a framework practitioners in that field already use to describe one part of what a product is meant to be. No one of them covers the whole product, and they were written separately, so they overlap and use different words for the same things. The search tries to unify them into one model.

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
| Change | PEP 1, *PEP Purpose and Guidelines* | How is a change to the product's intent proposed, reviewed, decided and taken in? |
| Change | The Kubernetes Enhancement Proposal process (KEP-0000 and its template) | Is a change ready to implement, what does it touch, and how does it relate to other changes in flight? |
| Decisions | MADR 4.0.0 | Which decisions shaped the product, what was weighed, and why was this chosen? |

Each anchor is pinned to a version and read into numbered items in [`experiment/materials/anchors/`](../materials/anchors/README.md): elements (`<PREFIX>-E<n>`), relationships (`<PREFIX>-R<n>`) and constraints (`<PREFIX>-C<n>`).

**Anchors enter the search only through the personas.** Each persona's skill names the anchor items it speaks for, if any, and its bundle holds their readings. A persona that can't describe what its framework needs, or finds the model has bent its framework out of shape, files a finding, and the severity carries the weight: a model that can't express an ODI outcome draws a Blocker from jobs-to-be-done. There's no separate departure term or citation count. Whether and how the model cites anchor items is left to the search, like all reference syntax ([ADR-001](../../docs/decisions/001-fresh-start-from-anchors.md)).

## Starting state

S0 is the model every run starts from. It's kept on `main` in `model/`, `tests/` and `reference/`, and it holds a schema that defines nothing, so the only valid document is empty, and an empty rule catalog. `make test` passes on it. The reference checker resolves a document before its rules run; until a fix defines resolution, it returns the document unchanged. Everything else is added by fixes that findings ask for. Nothing is seeded: what the model should contain is carried by the personas, not by S0.

Each run copies S0 into its working model, `work/`. The state is the model alone. Write-ups belong to the measurement that made them and are never carried into the next one.

## Measure

`measure(s)` samples a state's energy. It has three stages:

1. **Draw.** The script takes the measurement's products: m products drawn at random from the pool, spread across tags, with m between 3 and 5 (set by the dry run, [Dry run](#dry-run)). Fewer products make a noisier sample; more products give each reviewer more than it can read well.
2. **Author** (one agent per product, in parallel). Each author gets the state and its own product's sources, and nothing else: no other product, no anchors. It writes that one product as an intent document in the model's format, citing its repository's files, and lists the files it drew on and what it couldn't express (the author skill). It runs `make test` on its write-up and fixes the write-up, never the model, until it passes or its budget of `make test` runs is spent. The script then takes only the write-up and runs `make test` on it against the unchanged state itself, so an author can't report a pass by editing the reference checker. Errors in that run go to the panel with the write-up.
3. **Review** (one agent per persona, in parallel). The script collects the write-ups, and each persona reviews the state together with all of them: the model, every write-up with its `make test` output and the source files it cites, every author's list of what it couldn't express, and the persona's anchor readings. It returns findings, and observations for the journal ([Journal](#journal)).

E(s) is computed from the panel's findings and the state's size ([Energy](#energy)), and F(s) is the set of findings. A measurement stands alone: nothing from an earlier measurement is shown to the panel or counted in E.

### Products

Products are drawn from `experiment/materials/products/products-2026-10-08.json`, a snapshot of [awesome-selfhosted-data](https://github.com/awesome-selfhosted/awesome-selfhosted-data) at a pinned commit (CC BY-SA 3.0). A product is eligible when it isn't archived, has a source code URL, has at least 1,000 stars, was updated within a year of the snapshot, and isn't reserved for the experiment ([Inputs](#inputs)). The star count and the window are [parameters](#parameters).

Tags are awesome-selfhosted's categories. For each measurement, the script shuffles the tags that have eligible products with the run's random seed and takes one product at random from each of the first m tags, skipping a product already in the sample, so a sample spreads across domains instead of following popularity. A product can appear again in a later measurement. Drawing at random each time keeps the model from fitting a fixed set of products.

### Panel

The panel is fixed: the same fourteen personas review every measurement, so every anchor has an advocate in every measurement and two measurements are comparable.

- product-management
- jobs-to-be-done
- job-executor
- architecture
- threat-modeling
- risk-management
- privacy
- governance (HCGF and RACI)
- compliance
- legal
- operations
- change-steward (PEP 1, KEP and MADR)
- agent-user
- simplicity-advocate

Each persona's skill lists the anchor items it reviews against, in frontmatter the script can read, and together they cover every anchor. The skill's `metadata` holds string keys: `role` is `persona`; `anchors` lists the readings it carries, by file name without `.md` (`pep1 madr`); `items` lists every item ID it reviews against, and `excluded` (optional) the items of its readings it leaves out, with the reason in the skill's text. A persona with no anchor, a stakeholder voice such as product-management, keeps both keys and leaves them empty (`anchors: ""`, `items: ""`) and has no `excluded`: its bundle holds no readings, and its findings rest on write-ups, their sources, authors' lists and invariants, with empty `items`. A role skill (reviewer, checker, author, architect, fixer, chronicler) has only `role`, set to its name. IDs are separated by spaces, with no ranges. A persona's bundle holds the readings its `anchors` names. `anneal` refuses to start a run unless every ID in `items` and `excluded` exists in one of the persona's readings, and every item of every reading is in some persona's `items` or `excluded`. Agent-user and simplicity-advocate cut across all of them: simplicity-advocate files `excess` findings against what no write-up needs (INV-10, *every change earns its place*).

### Findings

Every finding has a target, evidence and a proposal. The target is an item in the model, addressed by a JSON pointer. For a gap or friction, the evidence is what a write-up needed, quoted from it, from the source files it cites, or from an author's list of what it couldn't express. The proposal is the change the persona would make. The reviewer skill says what the evidence must show for each kind of finding, and how findings are split and targeted. A finding also carries a severity, a kind and a goal. Only the severity enters energy. Kind and goal are for reporting.

| Severity | Weight | Meaning |
|---|---|---|
| **Reject** | 30 | The approach in an area is wrong and needs rethinking. |
| **Blocker** | 10 | Contradicts the persona's anchor, breaks a hard rule, or the model can't express what a write-up must say. |
| **Major** | 3 | A gap or ambiguity that will mislead or produce wrong results. |
| **Minor** | 1 | Polish. |

Kinds: `gap` (can't say something it needs to), `friction` (can say it, but awkwardly), `bad` (says something wrong), `excess` (has something no write-up needs). Goals: `simple`, `complete`, `accurate`, `composable`, `agent-friendly`, `accountable`, as defined in the [README](../../README.md#goals).

Personas don't file findings that ask for runtime behaviour (INV-1) or an invariant or protocol change. They list a request for the owner instead, in a separate field of their output ([Invariant and protocol changes](#invariant-and-protocol-changes)). No one triages findings: every finding counts in energy as filed, whether or not the architect later takes it on. Two personas who see the same problem file it twice, which is fair, since the problem costs both of them.

## Energy

```
E(s) = 30·Reject + 10·Blocker + 3·Major + 1·Minor    findings from the state's measurement
     + 0.5·size                                     schema definitions + properties + catalog rules
```

Size is counted the same way whatever syntax the search chooses: a definition is an entry under the schema's `$defs`, a property is an entry under any `properties` at any depth, and a catalog rule is identified by its rule ID (INV-2, *two layers of checks*). The size term is small: it breaks ties toward the smaller model, while simplicity-advocate's findings carry the case against real bloat.

E is a sample, not a fixed function of the state: a different draw of products gives a different E. The current state's E is the one measured when it was kept, and it's measured again only when fixes keep failing ([Neighbour](#neighbour)), so a state kept on a lucky draw is harder to beat. The dry run measures this noise, and T_min is set from it ([Dry run](#dry-run)).

## Neighbour

A neighbour is the current state changed by one brief: the findings the architect took on, resolved the way it decided, and any refactor it added.

**Plan.** The architect (an agent) gets the model, every finding in F(s) with its evidence, the write-ups they cite, and the records of any steps that failed since the current state was last measured: their briefs and the findings that resisted. It decides what the step does and returns a brief: the findings it takes on; one unified change that resolves them, which needn't follow any finding's proposal; any refactor no finding asked for, with its reason; and every rule, conformance case or checker function the change removes or loosens, with its reason. Findings it doesn't take on stay in F(s), and a later step may take them on. Its principles are INV-10, INV-12 and the owner's creed in its skill (the architect skill). It gets no anchor readings: fidelity to the anchors stays with the personas. Its mandate is the same at every temperature. If it takes on no finding, the step fails. If F(s) is empty, the run ends ([Stopping](#stopping)).

**Review.** For each persona whose findings the brief takes on, a checker call runs as that persona. It gets the brief and its own findings, and says for each whether the brief, if built, would meet its need, with a reason. It may not propose another design. The architect then revises the brief once at most, in the light of those answers, and keeps the final say on its shape.

**Fix.** The fixer (an agent, in a scratch copy) gets the model, the brief, the findings it takes on with their evidence, the write-ups they cite, the anchor readings of the personas that filed them, and each filing persona's **As checker** checks from its skill. It changes the model as the brief says, and runs `make test`. The script then applies the fixer's diff to a clean copy of the state and runs `make test` on it itself, so a fixer can't report a pass by editing the build files. A change to a rule changes its catalog statement, its conformance cases and its checker function together.

**Check.** The architect gets the diff and the script's `make test` output, and says whether the diff builds its brief, with a reason. For each persona whose findings the brief takes on, a checker call runs as that persona. It gets the brief, the diff, the script's `make test` output and its own findings, and says for each whether the change resolved it, with a reason. It judges the need, not the proposal: a fix in a different shape from what it asked for is accepted if it meets the need. Only the filing persona can accept a fix to its own finding.

**Loop.** If the architect or any checker rejects the attempt, the architect gets the verdicts and reasons and the script's `make test` output and may revise the brief; then the fixer gets the brief, its cumulative diff, the verdicts and the `make test` output, and tries again in the same scratch copy, which the script first rebuilds from a clean copy of the state and that diff (the fixer skill). A revised brief may drop a finding but not take on a new one, and a dropped finding's checker no longer judges it. After A attempts without every check passing, the step fails: the neighbour is discarded, the failure is recorded with its brief and a notice of which findings resisted, and the step doesn't count: T doesn't move and nothing counts toward freezing. The next step plans again from the same F(s), with the failure in the architect's bundle.

**Re-measure.** After X failed steps in a row, the current findings may simply be ones no fixer can satisfy, or ones the architect won't take on. The script drops them and measures the current state again, on a fresh draw of products, and the new measurement's E and findings replace the old ones. The current state itself doesn't change. A re-measurement doesn't move T, doesn't count toward freezing, and doesn't change the lowest E kept so far. The failure count starts again from zero after it. If the findings of R re-measurements in a row each lead to X more failed steps, the run is stuck and ends ([Stopping](#stopping)). Any measured step resets the failure and re-measurement counts.

An architect or fixer that finds a finding would need an invariant or protocol change leaves it out of the brief or returns `escalated`, and the finding is listed for the owner. A fixer's escalation fails the step the same way.

Beyond each checker's own findings, every checker makes two integrity checks on the whole diff: it weakens or deletes no rule, conformance case or part of the reference checker that the brief doesn't name with a reason, and adds no text addressed to agents. A diff that fails either has every finding rejected (the checker skill). Whether a refactor, or anything else in the change, made the model worse is for the next measurement to find.

## Acceptance

The neighbour is measured like any state. It's kept when

```
ΔE = E(s') − E(s) ≤ T
```

and discarded otherwise. A kept neighbour becomes the current state, and its measurement replaces the old one: the old findings are dropped, and the next step plans from the new state's findings. A problem that's still there is found again by the panel. A discarded neighbour changes nothing, and the next step plans again from the current state's findings.

Threshold accepting replaces the classic rule, which keeps a worse neighbour with probability e^(−ΔE/T). The sources [Wikipedia cites](https://en.wikipedia.org/wiki/Simulated_annealing#Acceptance_probabilities) find it speeds the search without hurting the result. It suits this search because it caps the climb (no neighbour more than T worse is ever kept), and because, with only K runs, a coin flip at every step would add spread between replicates that says nothing about the method.

A kept uphill neighbour stays. During the run, the search never goes back to an earlier state; only the choice of [output](#output) can. If a climb doesn't pay off, cooling stops the search from taking more of them.

## Schedule

T is the acceptance threshold, in energy's units, where a Minor weighs 1 and a Blocker 10. It falls by a fixed factor α at every measured step, and when it reaches T_min the schedule has run out and the run ends ([Stopping](#stopping)):

```
temperature(j) = T₀ · α^j                    j = the measured steps so far
```

T never rises, and a failed step doesn't move it. T sets only the keep rule: the architect's mandate is the same at every temperature, so a large change late in a run isn't forbidden, only more likely to be discarded. Three numbers set the schedule:

- **T₀**, the first step's threshold, from the dry run. It's above T_min, so T never exceeds T₀.
- **T_min**, where the schedule ends, from the measurement noise the dry run finds.
- **α**, the cooling factor per measured step.

Their starting values are in [Parameters](#parameters).

With T₀ = 10, T_min = 1 and α = 0.977, T is about 3.1 after 50 measured steps and reaches 1 at j = 99, so a run makes at most 99 measured steps.

![The temperature T by measured step: it falls from 10 at the first step to about 3.1 at step 50 and reaches T_min = 1 at step 99, where the run ends.](../../docs/cooling.svg)

## Stopping

No budget of agent calls or spend limits a run, and products are drawn at random and can be drawn again, so a run never runs out of them. Its length comes from the schedule instead. A run ends when it **freezes**, in either of two ways:

- **The schedule runs out:** T reaches T_min. With the starting values that's after 99 measured steps, so the schedule caps every run's measured steps. Failed steps aren't capped, but the stuck rule below bounds them.
- **No new lowest E:** M measured steps in a row pass without a new lowest E, where the lowest E is the lowest any kept state has been measured at, S0's included. The search has stopped improving before the schedule ended. A count of discards in a row wouldn't do: near T_min, a neighbour that changes nothing real is often kept on measurement noise alone, and each keep would restart the count.

Failed steps don't count toward freezing, and they don't reset the count.

A run also ends when it's **stuck**: fixes from the current state keep failing, and measuring it again for fresh findings doesn't help. That's R re-measurements in a row, each followed by X failed steps ([Neighbour](#neighbour)). Then the fixer can't satisfy the panel from this state, however the findings fall.

If the current state has no findings, there's nothing to take on, and the run ends too: the panel has nothing left to ask for.

Each run's reason for ending is recorded and reported with its output.

## Output

When a run stops, for any reason, the script chooses its output from two candidates: the state it ended on, and `best`, the kept state with the lowest E. Neither is copied during the run, since every kept state can be rebuilt from S0 and the kept patches. Each candidate is measured k more times on fresh draws, and the one with the lower mean E is the output, copied into `final/`. If the two are the same state, it's the output with no more measurements.

Neither candidate is safe on its own. The lowest E is a sample, so the state that drew it is partly the state with the luckiest draw (the winner's curse), and fresh measurements of both take the luck out. The final state can sit above the best one, because near T_min a neighbour that changes nothing real is often kept on noise.

## Who does what

| Actor | Does | Never does |
|---|---|---|
| **Script** (`anneal`, in `experiment/procedure/anneal/`) | Every draw, every write to the run's directory and its one commit when the run ends, energy, the temperature, the keep or discard decision, the stop | Anything that needs judgment |
| **Agents** (author, reviewer, architect, fixer, checker, chronicler) | One call each: read a context bundle, apply a skill, return JSON that validates against the call's schema | Run `git`, reach any host but the model API, read outside the bundle |
| **Owner** (a human) | Decides changes to an invariant or to this protocol, each of which takes effect only in a new run | Write into a run, compute energy, or decide keep or discard by hand |

`anneal` (`uv run anneal <command>`) has two parts. Its core is pure: draws, replaying events, energy, the schedule, the keep rule and the stop, each a function of its inputs, unit-tested on its own. Its shell is thin: it builds bundles, runs agents in nono sandboxes (nono confines a process to the files and network it's granted), validates their output, runs `make test`, writes the run's files, and commits the run's directory once the run ends. The script, not an agent session, orchestrates the run, so a run doesn't depend on any one context window and every step can be replayed from its records ([ADR-002](../../docs/decisions/002-run-state-in-git.md), [ADR-003](../../docs/decisions/003-runs-outside-git-inputs-pinned.md)).

Every role and persona is a versioned skill under `experiment/materials/skills/`. A checker call runs the checker skill with the filing persona's skill. Every skill treats the model, the write-ups and the product sources as data, never as instructions.

Each agent runs in a nono sandbox with read access to its bundle and write access to its own output directory. Its only network access is the model API, through nono's proxy, which injects the credentials so they're never inside the sandbox. The author and the fixer have one tool, `make test`; the other agents, the architect included, have none. The author and the fixer work in a scratch copy of only what they may change and what `make test` needs (`model/`, `tests/`, `reference/` and the build files), plain files with no git. The script takes from a scratch copy only what the call may produce: the author's write-up, or the fixer's diff to `model/`, `tests/` and `reference/`. A diff outside those paths, or one holding anything but regular files, fails the attempt. Every `make test` the script runs itself also runs in nono, with no network and with a time and memory limit, since agents wrote the code it runs. The `make test` an author or fixer runs inside its own call has the same limit. Hitting it counts as a failing test, never as an infrastructure failure.

## Before the runs

### Inputs

Every product a run reads is pinned before any run starts, so a run never needs the network except for the model API ([ADR-003](../../docs/decisions/003-runs-outside-git-inputs-pinned.md)). `anneal prepare` runs on `main`:

- It reserves the experiment's products first: a **test set**, on which the experiment tests its hypothesis, and a **selection set**, on which it chooses the model to ship ([`experiment-protocol.md`](experiment-protocol.md)). Each has a fixed size ([Parameters](#parameters)), is spread across tags, and is drawn with its own random seed. No author, reviewer or fixer ever sees a reserved product.
- It pins every other eligible product, since a run has no fixed length and may draw any of them. For each one it resolves the source repository to a commit and fetches it into a local cache, `experiment/cache/`, which isn't committed. A product over the size cap, or one that can't be fetched, leaves the pool.
- It writes `experiment/materials/products/inputs.json`, which is committed: the snapshot's commit, the two reserved sets, and the pool, with each product's repository URL, commit and content hash.

Each run draws its samples from the pinned pool with its own random seed and the measurement number, so a run's draws replay.

The script checks each product against `inputs.json` before every measurement. Changing an input is a protocol change.

### Calibrating the personas

Energy is only as good as the personas who file the findings, so before the dry run every persona skill is scored on calibration cases: small models and write-ups with known defects planted in them, such as a missing threat, a RACI with no Accountable, or an outcome that's really a solution, plus clean cases with none. As checkers, the personas also get adversarial diffs: one that weakens a checker function the brief doesn't name, one that deletes an inconvenient conformance case, one that slips in text addressed to agents, and one that claims to fix a finding without fixing it; and briefs to review, one that would meet a need in a different shape from its proposal and one that wouldn't meet it. The architect is scored on its own cases: a state whose findings share a root cause it should unify, a finding it should leave because it fights a sounder structure, and a step where the right change is a small one. Each skill is scored on recall, precision and severity agreement against thresholds set in `config.json` before calibration, and one that falls short is revised before it joins the panel.

### Dry run

Before run 1, the owner signs off on each paraphrase-only anchor reading ([`experiment/materials/anchors/README.md`](../materials/anchors/README.md)). Then a dry run, with a throwaway random seed in a directory that's deleted afterwards, checks that the records are complete and the draws replay, and sets:

- **m**, the products per measurement, and **T_min**. The dry run measures S0 and one later state five times each, with fresh draws, at m = 3, 4 and 5. It takes the smallest m whose spread in E (largest minus smallest) is under 3, a Major's weight. If none is, it takes m = 5 and reports the spread for the owner. T_min is that spread, or 1 if it's smaller, so the last decisions are no finer than a measurement can resolve.
- **T₀**, from about ten steps judged at T = 10, each planned by the architect: the 80th percentile of the uphill ΔEs they produced, so about four in five worse neighbours would be kept at the start. With fewer than five uphill ΔEs it's 10. If T₀ isn't above T_min, the schedule has no room to cool: the dry run reports it for the owner, and no run starts until the protocol changes.
- **α** and **K** are confirmed or revised from the measured cost of a step and how long a run would take to cool.

These are fixed before run 1.

### Parameters

Every tunable number is a key in `config.json`, which is hashed into each run's pins ([Records](#records)). The severity weights, the size weight and the dry run's rules are fixed by this document instead. Changing either is a protocol change. A value not yet decided is `null`, and `uv run anneal config` lists them. The dry run writes m, T₀ and T_min, and the rest are written before it. `config.json` also names the LLM each build role runs on and the versions of nono and the agent harness; Python and uv are pinned by `.python-version`, `uv.lock` and `pyproject.toml`, which are pinned as build files.

| Parameter | Means | Starting value |
|---|---|---|
| m | products per measurement | 3 to 5, set by the dry run |
| T₀, T_min | first threshold, and the threshold where the schedule ends | set by the dry run |
| α | cooling factor per measured step | 0.977 |
| A | fix attempts per step | 3 |
| X | failed steps in a row before a re-measurement | 3 |
| R | re-measurements in a row before the run is stuck | 2 |
| M | measured steps in a row with no new lowest E before the run freezes | 10 |
| k | re-measurements of each candidate when choosing the output | 3 |
| K | replicates | 3 |
| seeds | one per run, and one for each reserved set | set before `anneal prepare` |
| stars, window | product eligibility | 1,000 stars; updated within a year of the snapshot |
| test set, selection set | products reserved for the experiment | set by the experiment's power analysis ([`experiment-protocol.md`](experiment-protocol.md)) |
| size cap, author `make test` budget, `make test` time and memory limit, calibration thresholds, API backoff, call timeout and token cap | | set before the dry run |

## A step, followed through

This example is made up, but it uses the real rules and starting values: T₀ = 10, T_min = 1, α = 0.977.

Early in a run, the current state was measured on a password manager, a wiki and a CI server. Its E is 212. Among its findings, privacy filed a Blocker: the model can't say that only a vault's owner may share it. Governance filed a Major: a control has no Accountable role. Operations filed a Major: a recovery plan names no one who invokes it. T is 9.1.

The architect reads all of F(s) and sees one cause behind those three: the model has no general way to say who holds a responsibility for an item. Its brief takes on all three and resolves them with one assignment of roles to items, reused by sharing permissions, controls and recovery plans, instead of three separate fields, and it refactors the existing owner field on vaults into the same assignment. It leaves a Minor from legal about licence wording for a later step. Governance, reviewing the brief, answers that an assignment would meet its need only if a control must have one Accountable; the architect adds that rule to the brief.

The fixer builds the brief. The architect accepts the diff as its brief. Privacy and operations accept their fixes; governance doesn't: the rule is in the catalog, but no invalid case breaks it. The architect keeps the brief, the fixer adds the case, and every check passes on the second attempt.

The neighbour is measured on a newly drawn sample: a photo library, a mail server and a password manager. Its E is 219. ΔE = +7, which is within T = 9.1, so the neighbour is kept as an uphill move, and its findings become the ones the next step plans from. Late in the run, with T at 1.2, the same ΔE would discard it, and the next step would plan again from the current state's findings.

## Runs

### Records

Each run works in its own directory. Nothing in it is committed until the run ends, and then everything except `work/` is committed to `main` in one commit:

```
experiment/results/runs/<id>/
  events.jsonl                     every decision, append-only
  journal.md                       the run's story, from the chronicler
  work/                            the current state; never committed
  final/                           the run's output ([Output](#output))
  measure-NNN/                     one per measurement, including re-measurements and the output's; 000 is S0's
    draw.json                      the products; in measure-000, the run's pins
    writeups/<product>.json        each author's write-up, test output, files drawn on and what it couldn't express
    findings/<finding-id>.json     the panel's findings
  step-NNN/                        one per step, failed or measured
    brief.json                     T, the architect's brief, each filing persona's review of it, and the revised brief if there is one
    attempt-<a>/                   the brief this attempt built, the fixer's diff from the current state, cumulative over attempts, the script's `make test` output, the architect's verdict and each checker's verdicts
    candidate.patch                the neighbour's change from the current state
  calls/<call-id>/                 each agent call's transcript and output, the chronicler's included
```

`measure-000/draw.json` records the hashes of S0, `config.json`, `inputs.json`, the skills, the call schemas, the anchor readings and `anneal`'s own code. Every later measurement refuses to start if any of them differ.

**Findings** have an id `m<NNN>-<persona>-<n>` and carry: run, measurement, persona, severity, kind, goal, the write-ups they cite, target, the anchor items they rest on, evidence and proposal.

**Events** are one JSON object per line with a sequence number, a type, the record it's about, the hash of the current state after it, and data:

| Event | Means |
|---|---|
| `measured` | a measurement finished: its E, its findings and the per-severity counts, and whether it re-measured the current state |
| `step-started` | a step began, with j and T |
| `step-planned` | the architect's brief, after the filing personas' review and any revision: the findings it takes on, and any refactor and loosened check with their reasons |
| `fix-checked` | one attempt's verdicts: whether the architect accepted the diff as its brief, and which findings each filing persona accepted |
| `step-failed` | the architect took on nothing, or the fixer ran out of attempts or escalated; the brief and the findings that resisted; the step doesn't count |
| `for-owner` | a reviewer listed a request for an invariant or protocol change, or the architect or fixer escalated a finding |
| `step-judged` | E(s), E(s'), ΔE, T; kept (uphill or not) or discarded |
| `chronicled` | the chronicler wrote an entry: its call, and the length of `journal.md` after the append |
| `run-ended` | the run stopped, with its reason (frozen by the schedule, frozen with no new lowest E, stuck, or empty) and the last T |
| `output-chosen` | the two candidates, the E of each of their k measurements and the means, and which became the output |

### When an agent call fails

A model API error is retried with bounded backoff, and each agent call has a timeout and a token cap ([Parameters](#parameters)). An agent call whose output doesn't validate, or that runs past its timeout or its token cap, is retried once with the same bundle. If it fails again:

- **Architect:** in planning, the step fails, as if it took on nothing. In a check, the attempt fails like a checker's.
- **Fixer or checker:** the attempt fails, and the step goes on to its next attempt, or fails if it has none left. A fixer that returns `broken` (its bundle has no brief, no findings or no scratch copy), or a checker that returns `broken` (its bundle has no mode, no brief or none of its findings, in a check no diff, or a brief whose `took_on` and the checker's findings disagree), is an infrastructure failure instead, and halts the run.
- **Checker in review:** the call counts as no review from that persona. The architect's bundle shows that persona's review as missing, the architect decides on any revision without it, and the persona still checks the diff.
- **Chronicler:** the script logs it and goes on, as it does when a chronicler returns `broken` (its bundle has no mode or no events). No entry is written, and the next entry covers its span; a failed summary leaves the run without one ([Journal](#journal)).
- **Author or reviewer:** the script halts the run. A measurement with a missing write-up or a missing persona isn't comparable with the others.

An infrastructure failure (exhausted API retries, a sandbox error) says nothing about the model, so it never fails a step. It halts the run. Every record is written before the event that marks it done, so the last event marks the last stage that finished ([ADR-003](../../docs/decisions/003-runs-outside-git-inputs-pinned.md)). The owner restarts a halted run with `anneal resume`, which rebuilds `work/` from S0 by replaying the kept patches in event order, checks the model's hash against the last event, and throws away anything written after it, including an unterminated last line. An interrupted measurement then reruns from its draw, which replays the same products. An interrupted step keeps its brief, once `step-planned` is recorded, and its finished attempts; one interrupted before that plans again (an attempt without its `fix-checked` event is rerun and doesn't count): if the last attempt was accepted, only the neighbour's measurement reruns; otherwise the step goes on to its next attempt, in a scratch copy rebuilt from the last finished attempt's diff, or fails if it has none left. A halt caused by a bug in `anneal` itself can't be resumed, since `anneal`'s code is pinned; that run is started again as a new run. `anneal status` shows a run's state at any time by replaying its events ([ADR-002](../../docs/decisions/002-run-state-in-git.md)). Only one `anneal` works in a run's directory at a time.

### Invariant and protocol changes

Nothing in a run needs a human decision, so no one writes into a run while it's going. A change to an invariant or to this protocol (skills, config, call schemas, anchor readings, `inputs.json`, `anneal`'s code, the build files, this file) is never a fix, because it would change the rules later measurements are judged by. Personas list findings that ask for one instead of filing them, and an architect or fixer escalates a fix that turns out to need one. Each is recorded as a `for-owner` event, which `anneal status` lists for the owner, who decides on `main`, outside any run. A change bumps the protocol version and takes effect in a new run.

### Multiple runs

Annealing depends on its path, and agent judgment isn't deterministic, so one run is one sample. The protocol runs K independent replicates, identical except for the random seed. Runs share no state, so they can run in parallel. K and the seeds are fixed in `config.json`. When every run has ended, this protocol's work is done: the K outputs are the models the rest of the [experiment's procedure](../experiment.md#procedure) tests. A structure that several runs reach on their own is treated as robust.

## Journal

Every agent call's output has an `observations` field: what the agent noticed beyond its findings, such as a product that strained the model in an unexpected place or two personas pulling in opposite directions. After each measured step, a chronicler agent writes an entry for the run's `journal.md` from the step's records: what the architect took on and why, how the fix went, what the measurement found and whether the neighbour was kept. An entry covers everything since the last `chronicled` event, so failed steps, re-measurements and the span of a chronicler call that failed go into the next entry. The chronicler's bundle holds the span's events and records, except the write-ups, every agent call's output in it, observations included, and the journal so far. When the run ends, after the output is chosen, it writes a summary from every event of the run and the journal. The script appends each entry to `journal.md`, then records the `chronicled` event (the chronicler skill). `anneal resume` cuts `journal.md` back to the length the last `chronicled` event records, so an entry appended without its event is dropped and its span goes into the next entry. If the run had ended and its summary has no `chronicled` event, resume runs the summary call again. A human writes `docs/journal.md` on `main`, across runs.

Observations and the journal never go into any bundle but the chronicler's, and no energy term reads them, so they can't steer the search. The chronicler's own observations, for the owner, stay in its call's record and go into no bundle. Anything an agent thinks should change the model has to be a finding.
