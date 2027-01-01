# Building the model

This document explains how the model in [`spec/`](../spec/README.md) gets built: what we're aiming for, the search that gets us there, and how each part of that search works. It's written for the engineer who will implement the build harness. Where the pseudocode is specific, that's to make the design unambiguous, and the code doesn't have to look like it.

Some things aren't settled, and three markers say how:

- **Open** marks a question the owner has named and not yet decided.
- **Default** marks a recommendation the owner hasn't confirmed.
- **Unspecified** marks something the build will need that nobody has designed yet. These came up while this document was drafted from the owner's notes, and the owner hasn't reviewed the list. You'll hit them when you build, so raise them with the owner instead of deciding them yourself.

All three are collected in [Open questions](#open-questions) at the end.

[The goal](#the-goal) and [Threshold accepting](#threshold-accepting) explain why the build is a search and how the search works, and [The search at a glance](#the-search-at-a-glance) is the map to read before the rest. After that the sections follow the order a step runs, and [Data](#data) and [Parameters](#parameters) are reference. None of the search is built yet: `src/` has the sandbox, model access and agent helpers it will run on (see [On the stack](#on-the-stack)).

## The goal

### What we're building

One data model for a product's intent that every discipline can share: product management, architecture, security, privacy, risk, compliance, reliability and the rest. It has three published parts and one that travels with them:

- a **schema**, a JSON Schema that checks a document's syntax;
- a **rule catalog**, the semantic rules a valid document also meets;
- a **conformance suite**, valid and invalid cases that pin both down;
- the **checker code** that runs the rules. A change to a rule changes its catalog entry, its conformance cases and its checker code together, so the checker counts as part of the model.

### What a good model looks like

The [invariants](invariants.md) say it, and they're short enough to keep in your head:

- **Intent only** (INV-INT). The model describes what a product is meant to be, never what's observed running.
- **Drawn from the anchors** (INV-ANC). Fourteen established frameworks, such as C4, STRIDE, LINDDUN and OpenSLO, are pinned and read into numbered items in [`materials/anchors/`](../materials/anchors/README.md). The model draws from them.
- **Every part earns its place** (INV-ERN). Every addition is justified by an example that needs it.
- **Each concept exists once** (INV-ONE). When two disciplines mean the same thing, they use the same entity.
- **Two layers of checks** (INV-CHK). The schema checks syntax and the rules check semantics.

The build may not change an invariant. Only the owner can.

### Why it takes a search

Nobody can design this model up front. The fourteen anchors overlap, and they use different words for the same things and the same word for different things. Whether "asset" in a threat model is the same entity as "data store" in a data-flow diagram is the kind of question that only gets answered by trying to describe real products and seeing where the model breaks.

So that's what the build does. It writes real products up in a candidate model, has reviewers from each discipline say what the model couldn't express or got wrong, changes the model to fix some of that, and checks whether the change helped. It repeats, many times, with agents doing the writing and reviewing and the harness making every decision. The search method that decides which changes to keep is threshold accepting.

## Threshold accepting

Threshold accepting is a way to search for a good solution when there are far too many possible solutions to try them all. Gunter Dueck and Tobias Scheuer introduced it in 1990 as a simpler form of simulated annealing ("Threshold accepting: a general purpose optimization algorithm appearing superior to simulated annealing", *Journal of Computational Physics* 90, 161–175). This section explains it from the start, so you don't need to know simulated annealing first.

### The problem it solves

Say you have a way to score any solution, where lower is better, and a way to make a small change to a solution to get a nearby one, called a neighbour. A delivery route is a good example: the score is the route's length, and a neighbour swaps the order of two stops. In this build the score is called **energy**.

The obvious search is local search, sometimes called hill climbing: start somewhere, try a neighbour, keep it if it scores better, and repeat. It's fast, but it gets stuck. It stops at the first solution where every neighbour is worse, which is a **local minimum**, even when a much better solution sits on the other side of a few worse ones. Local search can never reach it, because getting there means accepting a step that makes things worse.

### Accepting a worse step, within a threshold

To get out of a local minimum, a search has to accept some worse neighbours. But a search that accepts every worse neighbour just wanders. So the search accepts a worse neighbour only when it's *not much* worse, and the meaning of "not much" shrinks as the search goes on.

Threshold accepting makes that rule exact. At each step there's a threshold, T. With ΔE as the neighbour's energy minus the current solution's:

```
keep the neighbour if ΔE ≤ T
```

A better neighbour has a negative ΔE, so it's always kept. A worse neighbour is kept only if it's at most T worse. Early on, T is large, so the search can climb over ridges between minima. Later, T is small, so it settles into whichever deep minimum it has found. When T reaches zero, the search is plain local search: it keeps only neighbours that are no worse.

### How it differs from simulated annealing

Simulated annealing uses a temperature where threshold accepting uses a threshold, and it keeps a worse neighbour with probability e^(−ΔE/T), so it rolls a die for every worse neighbour. A small step uphill is usually kept, and a large one rarely is, but either can go either way.

Threshold accepting drops the die. The same ΔE at the same T always gets the same answer, which has three practical benefits:

- **It's easier to reason about.** You can say exactly which moves a step allows: none worse than T.
- **It caps the climb.** No accepted step is ever more than T worse, whereas simulated annealing occasionally takes a large uphill step by luck.
- **It's cheaper.** There's no exponential or random number per step. Dueck and Scheuer also reported that it found results as good as or better than simulated annealing on the problems they tried.

The randomness that's left comes from which neighbour gets tried.

### The textbook algorithm

```
s = a starting solution
best = s
for each threshold T in the schedule (decreasing to 0):
    repeat n times:
        s' = a random neighbour of s
        ΔE = energy(s') − energy(s)
        if ΔE ≤ T:
            s = s'
            if energy(s) < energy(best):
                best = s
return best
```

The search keeps `best` because, with T above zero, the current solution can end up worse than one it passed earlier. Returning the best one seen costs nothing. This build's loop, in [The search loop](#the-search-loop), is this one with one scored step per threshold and the changes the noisy score below calls for.

### Choosing the thresholds

Three things set the schedule: where it starts, how it falls, and how many steps it takes at each threshold.

**Where it starts.** The first threshold should let the search accept a fair share of worse neighbours, but not all of them. A practical way to pick it is to measure: take a few hundred random neighbours of random solutions, record the ΔE of each one that's worse, and use a high percentile of those ΔEs (around the 80th, say) as the first threshold. That ties the threshold to the problem's own scale, so you don't have to guess what a typical step costs.

**How it falls.** Two common choices:

- **Geometric:** multiply T by a fixed factor α (such as 0.95) after each round, and stop when it's close enough to zero. This spends more steps at low thresholds, where the fine work happens.
- **From the data:** take the same sample of ΔEs, sort the worse ones from largest to smallest, and use evenly spaced percentiles as the thresholds, ending at zero. This keeps the schedule in proportion to the moves the problem actually has.

This build uses the geometric schedule, with `cooling_factor` as α.

**How many steps at each threshold.** More steps at each threshold means a better result and a slower search. The total, steps per threshold times the number of thresholds, is the search's budget, and it's usually set by how long you can wait.

### A small example

This is a made-up search with a schedule of four thresholds, 4, 2, 1 and 0, and two steps at each. Each line is one step: the current energy, the neighbour's energy, ΔE, and the decision.

| T | Current | Neighbour | ΔE | Kept? | Why |
|---|---|---|---|---|---|
| 4 | 50 | 53 | +3 | yes | 3 ≤ 4: a step uphill |
| 4 | 53 | 45 | −8 | yes | better |
| 2 | 45 | 48 | +3 | no | 3 > 2 |
| 2 | 45 | 46 | +1 | yes | 1 ≤ 2: a smaller step uphill |
| 1 | 46 | 41 | −5 | yes | better |
| 1 | 41 | 43 | +2 | no | 2 > 1 |
| 0 | 41 | 41 | 0 | yes | no worse |
| 0 | 41 | 42 | +1 | no | any step uphill is refused now |

The first step is the one local search would never take: it climbs from 50 to 53 and then finds 45 from there. A ΔE of +3 is kept at T = 4 and refused at T = 2, which is the schedule doing its job. The search ends at 41, which is also the best it saw.

### Searching with a noisy score

Sometimes a score can't be computed exactly, only estimated, so scoring the same solution twice gives two different numbers. Ours is like that: a model's energy comes from reviewing it on a few randomly drawn products, so measuring the same model twice gives two different numbers. Threshold accepting still works, with one limit: once T is smaller than the noise, a neighbour can be kept or refused on noise alone, and the last steps stop meaning anything. That has three consequences that shape the whole design:

1. The schedule ends at about the size of the noise (`min_threshold`), not at zero.
2. Every comparison is made on the same products. If the neighbour and the current model are measured on different draws, ΔE is mostly about which products were drawn.
3. The final choice between two candidates scores each several times and compares the averages, not one measurement each.

## The search at a glance

### The vocabulary

| Term | Means |
|---|---|
| **Candidate model** | One version of the model: schema, rules, conformance suite and checker. It lives in the run's own store, never in `spec/`. |
| **Product** | A real piece of software from the awesome-selfhosted snapshot in `materials/products/`, with its source pinned at a commit. |
| **Draw** | A few products picked at random, by tag, for one measurement. |
| **Write-up** | One product's intent, written in one candidate model's terms by a modeler agent, citing the product's source (see [What a write-up is](#what-a-write-up-is)). |
| **Finding** | One problem a reviewer found, with evidence and a severity: Blocker, Major or Minor. |
| **Measurement** | Writing a model up on a draw, reviewing the write-ups, and triaging the findings. Its result is a solution. |
| **Solution** | A candidate model plus the findings of one measurement of it, and the products it was measured on. |
| **Energy** | One number from a solution: its findings weighted by severity, plus a small weight for the model's size. Lower is better. |
| **Current** | The solution the search is working from. |
| **Best** | The best model the search has kept so far: the first measurement, until a kept neighbour beats it side by side on the same draw. Its findings are refreshed every scored step. Usually the same model as current. |
| **Neighbour** | A new candidate model made from the current one by one planned change. |
| **Step** | One attempt at a neighbour. A **scored step** produced a neighbour and measured it. A **failed step** gave up before that. |
| **Harness** | Our code. It draws products, runs agents, checks their output, computes energy and makes every keep-or-discard decision. |

### One picture

```mermaid
flowchart TD
    start([empty model]) --> measure0[measure it]
    measure0 --> stop{any reason to stop?}
    stop -- yes --> finish([choose and write the output])
    stop -- no --> neighbour[make a neighbour]
    neighbour -- step failed --> failed[count the failure,<br/>re-review the current solution if it keeps failing]
    failed --> stop
    neighbour -- candidate model --> draw[draw products]
    draw --> measure1[measure the best, current<br/>and candidate models on them]
    measure1 --> keep{"ΔE ≤ threshold?"}
    keep -- yes --> kept[the neighbour becomes current]
    keep -- no --> dropped[discard it;<br/>the current model keeps its fresh findings]
    kept --> best[track the best,<br/>on the same products]
    dropped --> best
    best --> stop
```

### One step, in words

This is one step from start to finish, before the detail.

The current solution is a model plus, say, fourteen findings against it. The harness offers five of them to a **finding selector**, picked at random and weighted so Blockers come up more often than Minors. The selector picks one or more that are worth fixing together.

A **requirements writer** restates what those findings need, without the fixes the reviewers proposed, so the design isn't anchored on the first idea anyone had. The reviewers who filed the findings check the requirements say what they meant. A **planner** designs one change that meets the requirements, and it's reviewed. A **decomposer** splits the plan into small tasks with dependencies, and that's reviewed. An **implementor** builds each task in a scratch copy of the model, and each task's diff is reviewed.

At every stage the harness first checks mechanically that nothing was dropped or invented on the way (every task traces back through a plan part and a requirement to a selected finding), and only then spends a review. Any stage that can't pass its review in three attempts fails the step.

If all of that passes, the harness runs **the gate**: the model's own tests, and a check that the change didn't quietly weaken any check the plan didn't name. What comes out is a new candidate model.

Now the harness draws three products and measures the current model and the neighbour (and the best, if it's a different model) on those same three: writes each up, reviews each, triages. ΔE is the difference in energy. If ΔE ≤ T, the neighbour becomes current. If not, it's discarded and a record of it is kept, so the next step doesn't try the same thing. Either way T cools a little, and the search checks whether it's time to stop.

Most of the cost is agents: thirteen reviewers per measurement, and a handful of writers and reviewers per stage.

## Solutions and energy

A search works on solutions: it scores one, makes a neighbour from it, and decides which to keep. In this build, a **solution** is a candidate model, the findings from one measurement of it, and the ids of the products that measurement used.

### The candidate model

The candidate model is one point in the search: the current solution's model, or a neighbour made from it by a change. It has the same parts as the published model, a schema, a rule catalog and a conformance suite, plus the checker code that runs the rules.

A candidate model lives in the run's own store, not in `spec/`. Most candidates are discarded, and the one a search ends with is still only a candidate until the owner reviews it. `spec/` holds a model only once one has been merged and given a version.

A candidate is a directory (Default):

```
schema/intent.schema.json     the schema
rules/rules.yaml              the rule catalog: id, severity, statement, hint
rules/checks.py               one checker function per rule, named by its id
cases/valid/, cases/invalid/  the conformance suite, one YAML file per case
```

Only the checker functions belong to the model. The engine that loads the model and runs the suite belongs to the harness, so an agent can't pass the gate by editing it (see [The gate](#the-gate)). It starts from v2's reference checker, and cases keep v2's form: an invalid case names each problem it expects by rule id or schema pointer, with a JSON pointer to where it is.

**The empty model** the search starts from is a schema that accepts only `{}`, an empty catalog, no checker functions, one valid case (`{}`) and one invalid case (an unknown property). It passes the gate, and every write-up of it is all `cannot_express`.

**A finding's target** is a file path in the candidate plus, for a JSON or YAML file, a JSON pointer into it: `schema/intent.schema.json#/$defs/asset`, `rules/rules.yaml#/rules/3`. A finding about a checker function targets its rule's catalog entry. An empty target means the model as a whole.

### Findings come from a measurement

A candidate model has no findings of its own. Its findings come from one measurement of it on a few products drawn at random, so measuring the same candidate on different products gives different findings. That's why a solution pairs a model with one specific measurement, and why a new neighbour has no findings until it's measured. The next change is planned from the current solution's findings, so they have to describe the current model and not an earlier one.

### Three kinds of finding

Reviews happen in several places, and findings from different places do different jobs. The kind says what a finding can do:

- **Model findings** come from the model review, the one inside a measurement. They're the only findings that count toward energy, the only ones offered to finding selection, and the only ones a solution holds. Each has a **target** (a file in the candidate and a JSON pointer into it, see [The candidate model](#the-candidate-model)), **evidence** (quoted from write-ups, the product sources they cite, or the modeler's list of what it couldn't express), a **proposal** (the change the reviewer would make) and the write-ups the evidence quotes. The write-ups stay with the finding, so anyone reading it later can check the evidence for themselves.
- **Stage findings** come from the reviews inside a step: requirements, plan, decomposition and implementation. They send their stage back to revise, and they're dropped once the stage passes or fails. Each stage has its own finding type, because each points at a different thing (a requirement, a plan part, a task, a line in a diff).
- **Harness findings** come from the harness's mechanical checks, such as "requirement R3 names no selected finding" or "these tasks form a cycle." No reviewer files them and triage never sees them. They're always Blockers, because the stage can't pass until they're fixed.

All three share a base: an id, evidence, a severity, and the reviewers who filed it. A finding has a list of reviewers, not one, because triage merges duplicates and a merged finding remembers everyone who filed a copy, so all of them get to check that the change met their finding.

### Energy

```python
def energy(solution):
    return finding_weight(solution.findings) + size_weight(solution.model)

def finding_weight(findings):                        # model findings only
    return sum(weights.severity[f.severity] for f in findings)

def size_weight(model):
    return weights.size * size(model)                # small
```

Severity is a label, not a number. A finding says it's a Blocker; it doesn't say what a Blocker costs. The weights that turn labels into numbers live in a separate `Weights` object outside the solution, so past solutions can be scored again under new weights without paying for another review. It's also why events record counts of findings by severity rather than energies wherever they can (see [Telemetry](#telemetry)).

The size term is a small pressure toward a smaller model, so that of two models with the same findings the smaller one wins, in the spirit of INV-ERN. **Open:** the severity weights, the size weight, and how size is counted.

## Measuring a model

A measurement takes a model and a draw and returns a solution.

```python
def measure(state, model, products):
    writeups = write_up(state, model, products)      # cached by (model, product)
    findings = review_model(model, writeups)         # always a fresh review of the whole set
    solution = Solution(model, findings, [p.id for p in products])
    emit(Measurement(...))
    return solution


def measure_together(state, models, products):
    # Several models on the same products, so the differences in their energies
    # come from the models and not from the draw. A model listed twice (the best
    # model is usually the current one) is measured once.
    unique = {m.digest: m for m in models}
    solutions = dict(zip(unique, parallel(measure(state, m, products) for m in unique.values())))
    return [solutions[m.digest] for m in models]
```

Three agents are involved. A **modeler** writes each product up in the model's terms, reading the product's pinned source, and lists what it needed and couldn't say. The **model review panel** reads all of the draw's write-ups together and files model findings. A **triager** cuts findings their evidence doesn't support, merges duplicates and drops pure polish (see [Reviews](#reviews)).

### What a write-up is

A write-up is a YAML document that passes the candidate's schema and rules, plus the two lists in `Writeup`: the source paths it draws on, and what the modeler needed and couldn't say, each naming the source path it came from (Default). A model that can't express something shows up in `cannot_express`, not in an invalid document, so reviewers see the gap as a gap.

The modeler reads the product's pinned source read-only and can run the harness's checker on its draft in the sandbox. The harness runs the checker again on what comes back, and sends problems back to the modeler, `attempts_per_stage` times at most. A write-up that still fails is a modeler failure (see [When something fails](#when-something-fails)).

### How products are drawn

The pool is the awesome-selfhosted-data snapshot in `materials/products/`, taken 2026-10-08: 1,353 products under 95 tags. A product is **eligible** when it isn't archived, has a source code URL, has at least `min_stars` GitHub stars, was updated within `updated_within` of the snapshot, and its source has been fetched at a pinned commit. With the starting values (1,000 stars, one year), 729 products are eligible, across 82 tags.

Sources are pinned before any run (Default). A script clones each product that passes the other filters, records the commit it got in a pins file in `materials/products/`, and keeps the clones in a cache outside git. `pinned_commit` comes from the pins file, so every run sees the same source for a product until the pins are refreshed on purpose.

```python
def draw_one_per_tag(products, count, rng):
    by_tag = group_by_tag(products)                  # a product with several tags is in each group
    tags = sorted(by_tag)                            # a fixed order before shuffling, so the seed decides
    rng.shuffle(tags)
    drawn = []
    for tag in tags:
        choices = [p for p in by_tag[tag] if p not in drawn]
        if choices:
            drawn.append(rng.choice(choices))
        if len(drawn) == count:
            break
    return drawn
```

```python
def draw_products(state):
    rng = random_for(state.seed, "draw", state.draws)   # see Seeding
    state.draws += 1
    products = draw_one_per_tag(eligible_products(), params.products_per_review, rng)
    state.drawn.append([p.id for p in products])     # a record only; nothing leaves the pool
    return products


def eligible_products():                             # filtered on every draw
    # SNAPSHOT: the awesome-selfhosted snapshot in materials/products/; taken is its date
    return [p for p in SNAPSHOT.products
            if not p.archived and p.source and (p.stars or 0) >= params.min_stars
            and p.updated is not None and p.updated >= SNAPSHOT.taken - params.updated_within
            and p.source_is_pinned]
```

Drawing by tag first spreads a measurement across kinds of software, so three password managers don't come up together just because there are a lot of them. It also makes a product in a small tag more likely to be drawn than one in a large tag, which is intended. A product is in at most once per draw (36 eligible products have more than one tag, hence the `not in drawn`), but it can come up again in a later draw: draws are with replacement, so the build never uses up the pool.

A draw comes up short only if fewer tags have an eligible product than `products_per_review`. The pool and the parameters are fixed for a run, so `search` checks this once at the start and refuses to run if it fails.

### Seeding

Every random choice, which products a draw takes and which findings get offered, comes from its own generator, built by hashing three things: the run's seed, the stream's name (`"draw"` or `"offer"`) and the choice's number in that stream.

```python
def random_for(seed, stream, number):
    digest = sha256(f"{seed}:{stream}:{number}".encode()).digest()
    return Random(int.from_bytes(digest[:8], "big"))
```

The generator gives four properties:

- **Each run sees different products.** A run gets a fresh 64-bit seed from the operating system unless one is passed in. The seed goes in the state and the output report.
- **Draws are independent of each other.** Draw 7 gets its own generator, so nothing about draw 6 leaks into it.
- **The streams don't collide.** Draw 5 and offer 5 hash differently.
- **A resumed run continues.** The counters are checkpointed, so a resumed run makes the next choice, not the first one again.

A seed doesn't replay a search. Agents aren't deterministic, so two runs with the same seed make different changes and end up in different places. What's fixed is narrower: draw *k* takes the same products in both runs, whatever happened before. That's useful for comparing two settings of the build on the same sequence of products, and it's why a seed is never reused by accident. Offers depend on the findings as well as the seed, so they differ between runs anyway.

### Caching write-ups, not reviews

The current and best models are measured every step, often for many steps in a row, and products are drawn with replacement, so the same model keeps meeting the same product. Write-ups are cached by the model's **digest** (a hash of its files, so equal content means an equal digest) and the product's id. A model is written up on a product once. A neighbour that undoes an earlier change lands on the same digest and hits the same entries. Each write-up is filed in the run's store the moment it's done, and the cache reads from there, so a resumed search never redoes one.

```python
def write_up(state, model, products):
    missing = [p for p in products if (model.digest, p.id) not in state.writeups]
    for product, writeup in zip(missing, parallel(modeler.write_up(model, p) for p in missing)):
        state.writeups[(model.digest, product.id)] = writeup
    return [state.writeups[(model.digest, p.id)] for p in products]
```

Reviews aren't cached. The panel reads a draw's write-ups together, and triage merges findings across them, so the findings for one set of products can't be split and reused for another. Caching a whole measurement by model and product set almost never pays: in a simulation of the draw, a model measured on 40 draws met the same set of three again 0.001% of the time, against 13.7% for a single product. So every measurement is a fresh review, which is also what a re-review after failures needs.

Reviewing each product on its own, so findings could be cached per product, was considered and rejected. It triples reviewer calls on every miss, and the neighbour is always a miss. It breaks MODEL_ARCHITECT's check that nothing in the model is needed by no write-up, which only works across the set. And reviewers stop seeing a gap repeat across products.

## The search loop

```python
def search(seed=None):
    state = SearchState(seed=seed if seed is not None else fresh_seed())
    telemetry.start(state.run, state.seed)
    state.current = measure(state, empty_model(), draw_products(state))
    state.best = state.current
    while True:
        reason = stop_reason(state)
        if reason:
            return finish(state, reason)
        take_step(state)


def take_step(state):
    telemetry.at_step(state.steps)
    try:
        candidate = make_neighbour(state)
    except StepFailed as failure:                    # selection picked nothing, a stage ran out of attempts, or the gate failed
        emit(FailedStep(...))
        after_failed_step(state)
        return
    products = draw_products(state)                  # one draw, used for every model
    current, neighbour, best = measure_together(state,
        [state.current.model, candidate.model, state.best.model], products)
    after_scored_step(state, candidate, current, neighbour, best)


def threshold(state):
    return params.start_threshold * params.cooling_factor ** state.scored_steps
```

The search starts from the [empty model](#the-candidate-model), which will have plenty of findings. The threshold is geometric: multiplied by `cooling_factor` after every scored step. Failed steps don't cool it.

### After a scored step

Every comparison is on the same products. Each scored step draws one set and measures the current, neighbour and best models on it. ΔE is the neighbour's energy minus the current model's, from this draw. The neighbour is a new best when it's kept and its energy is below the best model's, also from this draw. So a difference between two energies comes from the models, not the draw, and the best is never an old measurement that happened to be lucky. When best and current are the same model, as they usually are, that's two measurements a step, three when they differ, and we accept that cost because the write-up cache keeps a model from being written up twice on the same product.

```python
def after_scored_step(state, candidate, current, neighbour, best):
    t = threshold(state)                             # the T the stop check just saw
    state.scored_steps += 1
    state.failed_in_a_row = 0
    state.rereviews_in_a_row = 0
    delta = energy(neighbour) - energy(current)
    if delta <= t:
        state.current = neighbour
        state.discarded = []                         # a new parent: earlier attempts don't apply
    else:
        state.current = current                      # same model, the fresh findings
        state.discarded.append(Discarded(...))       # see below
    track_best(state, neighbour, best)
    emit(ScoredStep(...))


def track_best(state, neighbour, best):
    if state.current is neighbour and energy(neighbour) < energy(best):
        state.best = neighbour
        state.since_best = 0
    else:
        state.best = best                            # same model, the fresh findings
        state.since_best += 1
```

When a neighbour is discarded, the current solution still takes the findings from this step's measurement, because they describe the same model and they're the most recent, and the best solution is refreshed the same way (Default, for both). A side effect: the current model is measured on a new draw every step it survives, which gives a free estimate of the score's noise (see [Telemetry](#where-the-search-is)).

### Remembering what didn't work

A discarded neighbour was scored, so it counts toward the schedule and toward "no new best". It also leaves a **record**, so the next step doesn't make the same change again. The record holds the whole chain that made the neighbour (the findings it selected, its requirements, its plan and its tasks), the findings its own measurement filed, and the current model's findings from the same draw. Read side by side, the last two say what the change made worse on the same products, which is why it was rejected.

Some choices about the record:

- **It holds no ΔE.** ΔE is one noisy sample, and an agent would read more into the size of a miss than one draw supports. It's still in the run's trace.
- **It keeps the requirements**, so the next step can tell whether the last one misread the need or got the need right and the design wrong.
- **Who reads it:** finding selection, the requirements writer and the planner get every record since the current solution was adopted. On the plan review, SEARCH_HISTORIAN checks that a new plan is materially different from each and answers why they were rejected.
- **When it clears:** when a neighbour is kept, because there's a new parent. A re-review doesn't clear it, because the model the records were made from hasn't changed.
- **It can't pile up.** Every discard counts toward "no new best", so there are never more than `steps_without_new_best` records.

### After a failed step

A failed step produces nothing to measure. It doesn't cool the schedule or count toward "no new best", because a failure says nothing about whether the model is getting better. But then something else has to end a run of failures, or the search could fail forever.

```python
def after_failed_step(state):
    state.failed_in_a_row += 1
    if state.failed_in_a_row < params.failed_steps_before_rereview:
        return
    if state.rereviews_in_a_row == params.rereviews_before_stuck:
        state.stuck = True
        return
    state.current = measure(state, state.current.model, draw_products(state))  # same model, fresh findings
    state.rereviews_in_a_row += 1
    state.failed_in_a_row = 0
    emit(Rereview(...))
```

After `failed_steps_before_rereview` failures in a row, the current model is measured again on fresh products. That gives it a fresh set of findings, so a finding that no step can fix stops being the one selected. If `rereviews_before_stuck` re-reviews in a row are each followed by more failures, the search is stuck and stops.

### When something fails

Every failure becomes a retry, a failed step or a stop (Default):

| Failure | What happens |
|---|---|
| A call fails in transit: network, a 5xx, a rate limit | `chat_model()` retries it a few times with backoff; after that it's an agent failure |
| A structured response doesn't validate, or names a finding it wasn't offered | the agent is asked once more, with the error; a second bad response is an agent failure |
| An agent fails in a stage | the step fails, with that stage |
| An agent fails in a measurement (modeler, reviewer, triager) | the whole measurement fails, because one with a reviewer missing would score low for the wrong reason; in a scored step, the step fails |
| The first measurement fails | the run stops |
| A re-review fails | the current solution keeps its findings, and it counts as a re-review |
| The harness, the sandbox or the store fails, or credit runs out | the run stops and resumes from its last checkpoint |

### When to stop

```python
def stop_reason(state):
    if not state.current.findings:
        return "no findings left"
    if threshold(state) <= params.min_threshold:
        return "schedule ran out"
    if state.since_best == params.steps_without_new_best:
        return "no new best"
    if state.stuck:
        return "stuck"
    return None
```

"No new best" should be the usual reason. The schedule is a ceiling, not a plan: if runs keep ending because the schedule ran out, `cooling_factor` is lowered so the schedule allows fewer steps.

### Calibrating the thresholds

`start_threshold` and `min_threshold` come from a **calibration run** (Default): the search from the empty model with every neighbour kept, stopped after `calibration_steps` scored steps. Then:

- `start_threshold` is the 80th percentile of the positive ΔEs it saw, as in [Choosing the thresholds](#choosing-the-thresholds).
- `min_threshold` is the standard deviation of the last model's energy over `calibration_draws` fresh draws, the same noise estimate [Telemetry](#where-the-search-is) keeps during a run.

Measurements record counts by severity, so both numbers can be recomputed under new weights without another agent call. The calibration run's model is thrown away.

## Making a neighbour

```mermaid
flowchart LR
    select[finding selection] --> req[requirements]
    req <--> reqr[requirements review]
    req --> plan[planner]
    plan <--> planr[plan review]
    plan --> decomp[decomposer]
    decomp <--> decompr[decomposition review]
    decomp --> impl[implementor]
    impl <--> implr[implementation review]
    impl --> gate{tests and<br/>integrity pass?}
    gate -- yes --> candidate([candidate model])
    gate -- no --> failed([step failed])
```

```python
def make_neighbour(state):
    selected_findings = select_findings(state, state.current, state.discarded)
    requirements = write_requirements(selected_findings, state.discarded)
    plan = write_plan(requirements, selected_findings, state.discarded)
    tasks = decompose(plan)
    workspace = implement(tasks, state.current.model)
    check_gate(workspace, plan)
    return Candidate(workspace.model, selected_findings, requirements, plan, tasks)
```

It's a small software process: select, specify, design, break down, build, review each, so each hand-off is a place to check the work against the one before it, and each review has one question it owns.

### Every stage has the same shape

```mermaid
flowchart LR
    draft[draft] --> review[review]
    review -- clean --> done([pass it on])
    review -- findings --> attempts{attempts left?}
    attempts -- yes --> revise[revise with the findings] --> review
    attempts -- no --> failed([step failed])
```

The plan stage, written out:

```python
def write_plan(requirements, selected_findings, discarded):
    plan = planner.draft(requirements, discarded)
    findings = check_plan(plan, requirements, selected_findings, discarded)
    attempts = 1
    while findings:
        if attempts == params.attempts_per_stage:
            raise StepFailed("plan", "not approved", attempts, findings)
        plan = planner.revise(plan, findings, discarded)
        findings = check_plan(plan, requirements, selected_findings, discarded)
        attempts += 1
    return plan


def check_plan(plan, requirements, selected_findings, discarded):
    problems = plan_trace_problems(plan, requirements)   # harness findings
    if problems:
        return problems                                  # no panel until the trace holds
    return review_plan(plan, requirements, selected_findings, discarded)
```

Attempts count reviews, so the last revision is always reviewed. With 3 attempts, a stage gets its draft and up to two revisions reviewed, and fails if the third review still has findings. The requirements and decomposition stages are the same loop with their own agents and checks. They're written out separately in the code rather than behind one generic function, because each has its own panel, its own checks and its own idea of what it's looking at. Every review round, the first included, emits a `StageRound` event.

### Selecting findings

```python
def select_findings(state, current, discarded):
    offered = offer_findings(state, current.findings)
    selected_findings = finding_selector.select(current.model, offered, discarded)
    if not selected_findings:
        raise StepFailed("selection", "no findings selected")
    return selected_findings


def offer_findings(state, findings):
    rng = random_for(state.seed, "offer", state.steps)
    state.steps += 1
    if len(findings) <= params.findings_offered:
        return findings
    return weighted_sample_without_replacement(
        findings,
        weights=[weights.severity[f.severity] for f in findings],  # the same weights energy uses
        count=params.findings_offered,
        rng=rng,
    )
```

The selector is offered a random subset of the current findings, weighted by severity, not all of them. Two steps from the same parent then usually start from different findings, which is where the search's variety comes from. The price is that the selector can only combine findings that share a cause among the ones it's offered. Weighting makes a Blocker much more likely to come up than a Minor without ruling the Minor out. If the selector picks nothing, the step fails.

`offer_findings` is also what advances `state.steps`, the count of steps attempted. The offer is the one random choice every step makes, failed ones included, and its number in the `"offer"` stream is the step number, so one counter serves both. The selector returns finding ids. An id it wasn't offered makes the response invalid, handled like any invalid response (see [When something fails](#when-something-fails)).

### Requirements

The requirements restate what the selected findings need, without the reviewers' proposals, so the planner designs from the need and not from the first fix someone suggested. Each requirement names the selected findings it comes from.

### Traceability, checked by the harness

Before any reviewer sees a stage's output, the harness checks that the links hold both ways, one link further at each stage:

| Stage | Every item must link to... | Every target must be linked from... | Harness findings |
|---|---|---|---|
| Requirements | a selected finding | a requirement | `UntracedRequirement`, `UncoveredFinding` |
| Plan | a requirement (`meets`) | a plan part | `UnjustifiedPart`, `UnmetRequirement` |
| Decomposition | a plan part (`builds`) | a task | `UnplannedTask`, `UnbuiltPart` |

The decomposition also gets a DAG check: every dependency names a real task (`MissingDependency`) and there are no cycles (`DependencyCycle`).

So every task can be followed back through a plan part and a requirement to a selected finding, and nothing selected gets dropped along the way. These checks are mechanical, which is why the harness does them instead of a reviewer, and why they run first: no reviewer's time goes on a broken trace. One function does all three traces:

```python
def two_way_trace(items, targets, links):
    ids = {t.id for t in targets}
    dangling = [i for i in items if not ids & set(links(i))]
    linked = {target for i in items for target in links(i)}
    uncovered = [t for t in targets if t.id not in linked]
    return dangling, uncovered
```

### Implementation

```python
def implement(tasks, model):
    workspace = scratch_copy(model)                  # shorthand: a scratch_copy plus a make_sandbox over it, see below
    workspace.snapshot()                             # the baseline diff() compares against
    for task in topological_order(tasks):            # one at a time for now; independent tasks could run in parallel later
        implement_task(task, workspace)
    return workspace


def implement_task(task, workspace):
    before = workspace.snapshot()                    # so the review sees this task's changes only
    implementor.build(task, workspace)
    findings = review_implementation(task, workspace.diff_since(before))
    attempts = 1
    while findings:
        if attempts == params.attempts_per_stage:
            raise StepFailed("implementation", f"task {task.id} not approved", attempts, findings)
        implementor.fix(task, workspace, findings)
        findings = review_implementation(task, workspace.diff_since(before))
        attempts += 1
```

The **workspace** isn't part of the search state. It's the sandbox's scratch copy of the current model while a step is being built, and a failed step throws it away. The pseudocode gives it four operations: `snapshot()`, `diff_since(snapshot)` (one task's changes, for its review), `diff()` (the whole change against the current model, for the gate) and `model` (files the finished copy in the run's store under its digest and returns its `Model`).

In the code, the workspace will be a directory made by `scratch_copy(source, dest)` plus the sandbox `make_sandbox(dest, session_dir=...)` built over it. Snapshots only work when `session_dir` is given, outside every path the sandbox can reach, and every sandbox in the step has to use the same workspace and `session_dir`, because `diff()` compares against the baseline snapshot `implement` takes right after the copy. `Sandbox` already has `snapshot()`, `changes_since(number)` (a list of changed files) and `rollback(number)`. The text diff for reviewers and the gate is still to build: a unified diff with paths relative to the candidate's root, as `git diff --no-index` prints it, with new and deleted files in full (Default).

### The gate

```python
def check_gate(workspace, plan):
    if not workspace.diff():
        raise StepFailed("gate", "no change")
    if not tests_pass(workspace):
        raise StepFailed("gate", "tests fail")
    if weakens_unnamed_checks(workspace.diff(), plan):
        raise StepFailed("gate", "weakens a check the plan doesn't name")
```

The harness decides what passing means, from the whole change against the current model, so an agent can't pass by editing a test. A plan lists the rule ids and conformance cases it means to change (`changes_checks`). The gate fails any diff that weakens a check not on that list. This is the "gaming the checks" gap that [ADR-002](decisions/002-agents-in-nono-sandbox.md) says the sandbox doesn't close and the harness must.

`tests_pass` runs checker functions an agent just wrote, so by ADR-002's reasoning it runs in the sandbox, not in the harness's own process. The rest is Default:

- **The test command** is the harness's checker engine over the workspace. It passes when the schema is valid JSON Schema 2020-12, the catalog is well formed, every rule has a checker function and an invalid case and every function a rule, valid cases report nothing, and invalid cases report exactly what they expect.
- **Weakening a check** means, against the current model: a rule removed or its severity lowered, or a case removed or its document or `expect` edited. New rules and cases, schema changes, checker functions, statements and hints are free, because the unchanged cases still have to pass.
- **An empty change fails.** It would score the same as current, be kept, and wipe the records of what failed.

## Reviews

Every review runs the same five steps: pick the panel, spawn one agent per reviewer with its subject, run them in parallel, collect the findings, triage them.

```mermaid
sequenceDiagram
    participant H as harness
    participant P as panel (one agent each)
    participant T as triage
    H->>H: select the panel
    H->>P: spawn reviewers, each with its subject
    par each reviewer
        P-->>H: findings
    end
    H->>H: collect findings
    H->>T: all findings
    T-->>H: merged findings
```

```python
def run_panel(assignments):                          # [(reviewer, subject), ...]
    reviewers = [spawn_reviewer(member, subject, returns=list[subject.finding_type])
                 for member, subject in assignments]
    filed = parallel(r.review() for r in reviewers)
    findings = [f for review in filed for f in review.findings]
    subjects = [subject for _, subject in assignments]
    return triage_findings(findings, subjects, review=type(subjects[0]).__name__)
```

A **subject** is what a reviewer is handed, and each kind of review has its own (`ModelUnderTest`, `PlanUnderTest` and so on, in [Data](#data)), so a reviewer sees exactly what its question needs. The subject also names the finding type its reviewers must return, and the reviewer's structured output is checked against it. So a plan reviewer can't file a model finding.

### Triage

Triage decides whether there's real work. The triager is its own agent, separate from the reviewers, so whoever finds a problem isn't also the one deciding it's worth fixing. It does three things, in this order:

- **Cuts unsupported findings.** The triager reads each finding's evidence against the subjects the panel was handed, and the product sources they cite. A finding is cut when its quotes aren't there, or are there but don't show the problem it claims. Verifying comes first, so a false copy can't lift a merged finding's severity.
- **Merges duplicates.** A merged finding keeps its kind, the highest severity of its copies, and every reviewer who filed one.
- **Drops pure polish.** Only Minors can be dropped this way.

A stage is clean when triage returns nothing.

On the model review, triage changes energy: an unsupported finding doesn't count, a merged problem counts once, and a dropped Minor doesn't count at all. If the triager's judgment drifts between measurements, the score drifts with it. So the triager works from a tight brief, with these three tests (Default):

- **Supported:** its quotes are in the subjects or the sources they cite, and someone reading only the quotes would see the problem.
- **The same problem:** the same target, or one inside the other, and one change would close both.
- **Pure polish:** a Minor whose fix changes no document a write-up could express, no check's result and no task's outcome, such as naming, wording or layout. A Minor that narrows what can be said or built isn't polish.

### Who reviews what

| Review | Panel | Subject |
|---|---|---|
| Model | the twelve discipline reviewers and MODEL_ARCHITECT, fixed so measurements compare | the model and the draw's write-ups |
| Requirements | each reviewer whose finding was selected, plus REQUIREMENTS_ENGINEER | see below |
| Plan | the reviewers who filed the selected findings, plus CHANGE_ARCHITECT; SEARCH_HISTORIAN when there are discarded records | the plan, the requirements, the records |
| Decomposition | TECH_LEAD | the tasks and the plan |
| Implementation | CODE_REVIEWER and MAINTAINER | one task and its diff |

The **discipline reviewers** are one role per discipline in the task suite ([`materials/tasks/README.md`](../materials/tasks/README.md)). Each reads only its own anchor readings and files a finding when the model can't express what its anchor needs, or bends it out of shape (INV-ANC):

| Discipline | Anchors | Role |
|---|---|---|
| product | ODI | PRODUCT_MANAGER |
| architecture | C4 | SYSTEMS_ARCHITECT |
| data flow | DFD3 | DATA_FLOW_ANALYST |
| security | STRIDE | THREAT_MODELER |
| risk | NIST SP 800-30 | RISK_ANALYST |
| privacy | LINDDUN | PRIVACY_ENGINEER |
| controls | HCGF, OSCAL | COMPLIANCE_ANALYST |
| reliability | OpenSLO | SITE_RELIABILITY_ENGINEER |
| continuity | NIST SP 800-34 | CONTINUITY_PLANNER |
| accountability | RACI | PROGRAM_MANAGER |
| change | PEP 1, KEP | CHANGE_STEWARD |
| decisions | MADR | DECISION_STEWARD |

**The requirements review is the one with different subjects per reviewer.** A reviewer whose finding was selected, on its own or as one of the reviewers on a merged finding, sees only its own selected findings and the requirements that name them, and answers one question: does each requirement capture what my finding meant? It doesn't judge requirements it had no part in, so each filer confirms the need before anyone designs for it. The reviews after it carry the need forward: the plan is checked against the requirements, the tasks against the plan, each diff against its task. REQUIREMENTS_ENGINEER sees every requirement and judges them on form.

```python
def review_requirements(requirements, selected_findings):
    assignments = []
    for reviewer in reviewers_who_filed(selected_findings):
        theirs = [f for f in selected_findings if reviewer in f.reviewers]
        ids = {f.id for f in theirs}
        informed = [r for r in requirements if ids & set(r.traces_to)]   # never empty: the trace check ran first
        assignments.append((reviewer, RequirementsUnderTest(informed, theirs)))
    assignments.append((REQUIREMENTS_ENGINEER, RequirementsUnderTest(requirements, selected_findings)))
    return run_panel(assignments)
```

### What each non-discipline reviewer checks

Each owns one question, grounded in a published standard where a good one exists, so it judges against something it can cite instead of taste:

- **MODEL_ARCHITECT** (model review): every part earns its place (INV-ERN); each concept exists once, and two disciplines that mean the same thing use the same entity (INV-ONE); names are consistent; nothing is there that no write-up needs. Its findings count toward energy, which is why it's tied to the invariants.
- **REQUIREMENTS_ENGINEER** (requirements review): the characteristics of a well-formed requirement in ISO/IEC/IEEE 29148, such as necessary, unambiguous, singular, feasible, verifiable and traceable. The harness already checked each requirement names a finding; this reviewer checks the finding really supports it. A requirement that states a solution instead of a need fails.
- **CHANGE_ARCHITECT** (plan review): the smallest change that meets the requirements; it fits the model's structure or says why it changes it; it unifies related needs instead of patching each one, so one part meeting several requirements usually beats one part per requirement. It checks each part really meets what it claims. No single standard fits, so it works from a written checklist.
- **SEARCH_HISTORIAN** (plan review, only when there are records): files a finding if the plan is materially the same as a discarded one, or doesn't answer the findings that got it rejected. Giving this one reviewer the job means the discipline reviewers only judge whether the plan meets their needs.
- **TECH_LEAD** (decomposition review): do a part's tasks build all of it, does each task do only what its parts ask, and is each small enough to build and check alone?
- **CODE_REVIEWER** (implementation review): does the diff build the task as written, nothing missing and nothing beyond it? Whether tests pass is the gate's job.
- **MAINTAINER** (implementation review): rule statements and hints are clear, each conformance case tests one thing, the schema and checker code are readable. It works from a written checklist.

None of the checklists or role briefs are written yet. [Prompts](#prompts) says how a reviewer's prompt is put together.

## Finishing

When the search stops, there are two candidates for the output, the current solution and the best, and usually they're the same model. When they differ, the last step compared them on one draw, which is one noisy sample. So before choosing, they're measured side by side on `final_rescores` more draws. The current model wins if its mean energy over those draws is no higher than the best's, so a tie goes to current. Write-ups either model already has are reused.

```python
def choose_output(state, current, best):
    if current.model.digest == best.model.digest:
        return current, []
    deltas = []
    for _ in range(params.final_rescores):
        now, then = measure_together(state, [current.model, best.model], draw_products(state))
        deltas.append(energy(now) - energy(then))
    return (current if mean(deltas) <= 0 else best), deltas
```

The output is a directory holding the chosen model, and a report for the owner: why the search stopped, and the seed. The output is still a candidate. The owner reviews it, and only a merge by the owner puts a model in `spec/` with a version.

## Who does what

- **The harness** draws products, runs the mechanical checks and the gate, computes energy, makes every keep, discard and stop decision, and does every write to the run's store. It's ordinary deterministic Python, apart from calling agents.
- **The agents** each do one job per call: modeler, selector, requirements writer, planner, decomposer, implementor, reviewers, triager. Each runs as a Deep Agent (LangChain's agent harness with file tools and a shell) with every file operation and command in the nono sandbox, which the kernel enforces through Landlock on Linux ([ADR-002](decisions/002-agents-in-nono-sandbox.md)). Writing agents get read-write access to their scratch copy only. Reviewers and the triager get nothing writable but their own working directory.
- **The owner** owns the invariants, this document and the merge into `spec/`.

Records: LangGraph checkpoints hold the search state. LangSmith holds the traces. The run's directory holds the event log and the store of models. Nothing is tracked in git until the owner merges an output into `spec/`.

## Prompts

Every agent's prompt is put together from short parts, and each part says one thing once. What a Blocker is and how to quote evidence are each written in one place and included wherever they're needed. Nothing is copied from one prompt into another.

### Built from parts

A prompt is the same four layers, in the same order, for every agent:

1. **Shared parts**, included by name from one folder of fragments.
2. **The job frame**: what this kind of agent does, such as reviewing, writing up, planning or triaging.
3. **The role brief**: who this agent is, when several agents share a job (see [Role briefs](#role-briefs)).
4. **The subject**: the data for this call, rendered from the subject's class by code, never written as prose.

The fragments, and who includes them:

| Fragment | Says | Included by |
|---|---|---|
| `project` | what intent-spec is, in a paragraph, where the invariants and anchor readings are, and that the invariants and this document are fixed: agents work within them | every agent |
| `severity` | what Blocker, Major and Minor each mean, one line each, and when a problem earns the higher one | reviewers, triager, selector |
| `findings` | one problem per finding, quote the evidence, a proposal is optional, no findings is a valid answer | reviewers |

| Agent | Job frame | Fragments | Role brief |
|---|---|---|---|
| reviewer | review | `project`, `severity`, `findings` | one per role |
| triager | triage | `project`, `severity` | none |
| selector | select | `project`, `severity` | none |
| modeler, requirements writer, planner, decomposer, implementor | one each | `project` | none |

The rules that keep the parts from repeating each other:

- **Each fact has one home.** If two prompts need it, it becomes a fragment, and both include it. A fragment doesn't restate another fragment.
- **Field meanings live in the schema.** What a finding's `target` or `proposal` holds is in the field's description, which structured output puts in front of the model. No fragment or brief explains a field.
- **Later layers narrow, they don't contradict.** A brief can say what a role cares about. It can't redefine a severity or change how findings are filed.
- **The composed prompt is readable.** `make test` renders every agent's full prompt, so a person can read exactly what an agent gets, and a change to a fragment shows up in every prompt that includes it.

The `severity` fragment, in full (Default):

> - **Blocker:** the subject can't do its job. It contradicts an anchor, an invariant or its sources, or leaves out something it must have.
> - **Major:** it works, but will lead to wrong work: a concept bent to fit, an ambiguity two readers would settle differently, a gap a likely product will hit.
> - **Minor:** a small gap that doesn't change what can be said or built, or polish.
> - Torn between two, pick the lower.

Where the fragments live is Default: `src/intent_spec/prompts/`, one Markdown file each, with role briefs under `prompts/roles/`. Whether a layer is passed as the system prompt or as a Deep Agents skill is an implementation choice. The layers and their order stay the same either way.

### Role briefs

A role brief is the only layer that differs between reviewers: who the role is, what it's after, and what it judges against. Nothing else. A brief is a few lines a person can read at a glance, and a reviewer can act on it without another document to explain it.

```markdown
# THREAT_MODELER

You're a threat modeler who works in STRIDE.

Goal: the model can say everything a STRIDE threat model of this product
needs, without bending STRIDE's concepts to fit.

References:
- materials/anchors/stride.md
- INV-ANC in docs/invariants.md
```

Whatever a brief leaves out has another home:

| Not in the brief | Where it lives |
|---|---|
| what to review | the subject |
| what a finding holds | the finding type's field descriptions |
| severities, filing findings | the `severity` and `findings` fragments |
| a checklist (CHANGE_ARCHITECT, MAINTAINER) | a reference file the brief names |
| what the reviewer can touch | the sandbox |

So a brief holds three things:

- **Who**: one line naming the role and the practice it works in.
- **The goal**: the role's one question from [What each non-discipline reviewer checks](#what-each-non-discipline-reviewer-checks) or the discipline table, written as the outcome it wants, not as steps.
- **References**: paths the reviewer reads with its file tools, not pasted text. The brief stays short however long a standard is, and the reviewer reads the parts the subject calls for.

The twelve discipline briefs differ only in role, discipline and anchors, so they can be generated from the discipline table. The triager has no role brief, but its job frame has to be tight, for the reason given in [Triage](#triage).

## On the stack

The design doesn't depend much on the libraries, but this is how it maps onto the ones we've chosen.

- **LangGraph** runs the search and checkpoints `SearchState`, so a run that stops can resume. Everything a resumed search needs is in the state, and nothing else is. Models are referred to by digest, with their files in the run's store, so the state stays small. A resumed run reruns the part of a step that was running when it stopped. Checkpoints fall after each stage and each measurement (Default), so that part is at most one stage. Implementation is one stage, so a run that stops mid-implementation starts it again from a fresh scratch copy. Write-ups are filed as they finish, so none is done twice.
- **Agents**: `intent_spec.agents.deep_agent` builds one; `intent_spec.sandbox.make_sandbox` and `scratch_copy` build its sandbox and workspace (see [Implementation](#implementation)).
- **Typed output** uses LangChain's native structured output, not BAML ([ADR-001](decisions/001-langchain-stack-not-baml.md)). `intent_spec.models.structured` wraps it. A response that doesn't validate raises; it's never repaired silently. That's how "a reviewer returns a list of its subject's finding type" is enforced.
- **Errors** are handled as [When something fails](#when-something-fails) says.
- **Model access** goes through OpenRouter. `intent_spec.models.chat_model()` exists so every chat model is built the same way: it pins the provider when asked, and works around two bugs in langchain-openrouter that its docstring describes. It's also where the `AgentCall` callback attaches.
- **LangSmith** holds traces, tagged with the run, step, stage and role, so a number in the event log leads to the calls behind it.

What's in `src/` today is the groundwork: the sandbox and its escape tests, `chat_model` and `structured`, `deep_agent`, a placeholder `Review` schema, and a one-node graph. None of the search exists yet.

### Building it in pieces

Nothing here dictates an order, but the design splits well. Almost all of the harness is deterministic and can be written and tested with fake agents that return canned output: the draw and the seeding, the trace and DAG checks, the stage loops, the keep rule, best-tracking, re-reviews and stopping. It's worth having the search run end to end on fakes before any real agent is involved, because then any later problem is in an agent, and the loop is already known to work.

The traceability checks and `draw_one_per_tag` are small enough to test exhaustively. Most of the cost and uncertainty are in the agents' briefs, and those are easier to iterate on once the loop around them is known to be right.

## Telemetry

Telemetry answers two questions: where a search is while it runs, and what to change so the next run gets as far for less. The harness makes every decision, so it records them. Agents don't report on themselves.

### Where events go

```python
def emit(event):
    event = replace(event, run=telemetry.run, step=telemetry.step, at=now())
    telemetry.log.append(event)                      # one JSON line in the run's events.jsonl
    telemetry.tag_current_trace(event)               # the same ids on the LangSmith trace
```

- **The event log** is a JSONL file in the run's directory, one event per line, typed by the classes under [Events](#events). Dashboards and comparisons between runs read it.
- **LangSmith traces** carry the same run and step ids.
- **`AgentCall`** events come from a LangChain callback attached by `chat_model()`, so every LLM call is counted and costed without the stages doing anything.

Telemetry isn't search state. `emit` reads the run and step from a context that `search` and `take_step` set, the way tracing does, and nothing the search decides ever reads an event. A resumed run appends to the same log; the part of a step that gets rerun is logged twice, and the step number tells them apart.

### Where the search is

A live view, computed from the log as it grows. It starts in the terminal and may become a dashboard later.

- **Progress against each stop rule.** How far T has fallen from `start_threshold` toward `min_threshold`. Scored steps left before "no new best". Failures in a row before the next re-review.
- **Energy over time.** Current and best energy per scored step, each ΔE marked kept or discarded.
- **How often worse steps are kept**, over a rolling window. It should start high and fall with T. Near 100% throughout means T starts too high. Near 0% from the start means the threshold isn't doing anything and this is plain local search.
- **Where steps fail.** Of the steps started, how many get through each stage and the gate, how many are scored, and how many kept. This shows where work is thrown away.
- **Spend.** Cost and time, by stage and by role.

**A free noise estimate.** Every step a current model survives, it's measured again on a new draw. The `energy_current` values across `ScoredStep`s that share one `current` digest are a sample of that model's energy on different products, and their spread is the score's noise. That's what `min_threshold` is meant to match, so every run checks its own calibration.

### Making the next run cheaper

The headline number is **cost per unit of energy reduced**: money spent divided by how far the best energy fell. Plot best energy against cumulative cost and you get one curve per run, and comparing curves shows whether a change to the build made the search cheaper. Each setting has a metric that says which way to move it:

| Setting | Metric that tunes it | What to do |
|---|---|---|
| `cooling_factor`, `start_threshold` | stop reasons across runs; how often worse steps are kept | if runs mostly end with "schedule ran out", lower `cooling_factor` |
| `min_threshold` | the noise estimate | set it to about the noise |
| `attempts_per_stage` | the attempt on which each stage passes | if a stage almost never passes on its last attempt, give it one fewer; attempts could be set per stage |
| `findings_offered` | how many offered findings the selector takes, and the keep rate | if it nearly always takes one of five, offer fewer |
| `failed_steps_before_rereview`, `rereviews_before_stuck` | how often a re-review leads to a scored step | if re-reviews rarely help, the search is stuck sooner than the rule says |
| `products_per_review` | the noise estimate against the cost of a measurement | fewer products only if the noise stays well under the early thresholds |
| the model for each role | the role's cost against how often its stage sends work back | try cheaper models where a role rarely finds problems, and test the swap in a LangSmith experiment |
| the triager's brief | cut, merge and drop rates in `Triage` events on the model review | rates that drift across a run mean the brief is too loose |

Three things keep comparisons between runs fair:

- **The same seed** gives two runs the same sequence of products, so a difference between settings isn't draw luck.
- **Counts, not scores.** `Measurement` events keep findings by reviewer and severity, so a past run can be rescored under new weights (see [Energy](#energy)).
- **Energy by discipline.** The counts by reviewer show which disciplines make up the energy, so a run shows where the model is weakest and whether the search is moving those findings or only the easy ones.

## Data

Every class the pseudocode uses. Ids are strings. Everything is a frozen dataclass except `SearchState`.

### The search's state

`SearchState` is what LangGraph checkpoints.

```python
@dataclass
class SearchState:
    seed: int
    run: str = field(default_factory=new_id)         # names the run in its events and traces
    current: Solution | None = None                  # None only before the first measurement
    best: Solution | None = None
    discarded: list[Discarded] = field(default_factory=list)  # since the current solution was adopted

    # The schedule and the stop rules
    scored_steps: int = 0                            # cools the threshold
    since_best: int = 0
    failed_in_a_row: int = 0
    rereviews_in_a_row: int = 0
    stuck: bool = False

    # Counters that, with the seed, pick each random choice's numbers
    draws: int = 0                                   # every draw, including re-reviews and final re-scores
    steps: int = 0                                   # neighbours attempted, failed ones included

    # Caches and records
    writeups: dict[tuple[str, str], Writeup] = field(default_factory=dict)  # (model digest, product id); each also filed in the store
    drawn: list[list[str]] = field(default_factory=list)  # product ids of every draw, in order
```

### Models, products, write-ups

```python
class Model:
    digest: str                                      # a hash of its files
    path: str                                        # a read-only copy in the run's store, named by digest

class Product:                                       # one snapshot entry, plus its pinned source
    id: str
    name: str
    tags: list[str]
    source: str | None                               # source code URL
    stars: int | None
    updated: date | None
    archived: bool
    pinned_commit: str | None                        # set once the source is fetched into the cache

    @property
    def source_is_pinned(self) -> bool:
        return self.pinned_commit is not None

class Writeup:
    model: str                                       # digest
    product: str
    document: str                                    # YAML that passes the candidate's schema and rules
    sources: list[str]                               # paths in the pinned repository it cites
    cannot_express: list[str]                        # what the modeler needed and couldn't say, each with its source path
```

### Findings

```python
class Severity(Enum):
    BLOCKER, MAJOR, MINOR

class Finding:                                       # never made directly
    id: str
    evidence: str
    severity: Severity
    reviewers: list[str]                             # more than one once triage merges copies

class ModelFinding(Finding):
    target: str                                      # a JSON pointer into the model
    writeups: list[tuple[str, str]]                  # (model digest, product id) the evidence quotes
    proposal: str

class StageFinding(Finding):
    proposal: str | None = None                      # a reviewer may name a problem without a fix

class RequirementsFinding(StageFinding):
    requirement: str | None                          # None for the set as a whole
    finding: str | None = None                       # for a filer: its own finding the requirement misreads

class PlanFinding(StageFinding):
    part: str | None                                 # None for the plan as a whole
    requirement: str | None = None                   # a requirement the part claims to meet and doesn't
    repeats: str | None = None                       # SEARCH_HISTORIAN: the discarded record it repeats

class DecompositionFinding(StageFinding):
    task: str | None
    part: str | None = None                          # a plan part its tasks don't fully build

class ImplementationFinding(StageFinding):
    location: str                                    # a file and line in the task's diff

class HarnessFinding(Finding):                       # severity is always BLOCKER, reviewers ["harness"]
    ...                                              # subclasses in the traceability table, plus:
                                                     # MissingDependency(task, depends_on), DependencyCycle(tasks)
```

The finding classes are keyword-only, so subclasses can add fields after the base's defaults. Triage works on the base class, so merging and dropping work the same for every review, and a merged finding keeps its subclass.

### Solutions and what a step makes

```python
class Solution:
    model: Model
    findings: list[ModelFinding]                     # after triage
    products: list[str]                              # the draw they came from

class Requirement:
    id: str
    need: str                                        # what's needed, with no solution in it
    traces_to: list[str]                             # selected finding ids

class PlanPart:
    id: str
    change: str                                      # one change, and why it's made this way
    meets: list[str]                                 # requirement ids

class Plan:
    id: str                                          # new for each draft and revision
    summary: str
    parts: list[PlanPart]
    changes_checks: list[str]                        # rule ids and conformance cases it means to change

class Task:
    id: str
    description: str
    builds: list[str]                                # plan part ids
    depends_on: list[str]                            # task ids

class Candidate:                                     # what a step that passed the gate hands on
    model: Model
    selected_findings: list[ModelFinding]
    requirements: list[Requirement]
    plan: Plan
    tasks: list[Task]

class Discarded:                                     # the record of a scored neighbour that wasn't kept
    id: str
    selected_findings: list[ModelFinding]
    requirements: list[Requirement]
    plan: Plan
    tasks: list[Task]
    findings: list[ModelFinding]                     # its own measurement, on the step's draw
    parent_findings: list[ModelFinding]              # the current model's, on the same draw
```

### Review subjects

```python
class ModelUnderTest:           finding_type = ModelFinding;          model, writeups
class RequirementsUnderTest:    finding_type = RequirementsFinding;   requirements, findings
class PlanUnderTest:            finding_type = PlanFinding;           plan, requirements, discarded
class DecompositionUnderTest:   finding_type = DecompositionFinding;  tasks, plan
class ImplementationUnderTest:  finding_type = ImplementationFinding; task, diff
```

### Events

Every event carries `run`, `step` (the neighbour attempt it happened in) and `at`, filled in by `emit`. Events record counts rather than weighted scores wherever they can.

| Event | When | What it adds |
|---|---|---|
| `ScoredStep` | after each scored step | the threshold; best, current and neighbour energies; ΔE; kept; new best; `since_best`; current and best digests; the products |
| `FailedStep` | a step fails | the stage, the reason, attempts, the last round's findings by kind |
| `StageRound` | each review round of each stage | stage, attempt, task (on implementation), findings by kind and by severity |
| `Measurement` | each measurement | model digest, products, energy, findings by reviewer then severity, write-ups reused |
| `Triage` | each triage | the review, how many filed, cut as unsupported, merged away, dropped as polish |
| `Rereview` | each re-review | re-reviews in a row, the new energy |
| `Stopped` | the end | the reason, scored steps, steps, the chosen digest, the final re-score deltas |
| `AgentCall` | every LLM call | role, OpenRouter model id, stage, tokens in and out, cost, seconds |

## Parameters

Every function reads these from `params`. The two weights live in a separate `Weights` object, for the reason in [Energy](#energy).

| Parameter | Means | Starting value |
|---|---|---|
| `start_threshold` | the first threshold | from a calibration run |
| `min_threshold` | where the schedule ends; about the size of the score's noise | from a calibration run |
| `cooling_factor` | what the threshold is multiplied by after each scored step | 0.977 |
| `products_per_review` | products in each draw | 3 |
| `min_stars` | fewest GitHub stars an eligible product has | 1,000 |
| `updated_within` | how recently before the snapshot an eligible product was updated | one year |
| `findings_offered` | how many findings the selector is offered each step | 5 (Default) |
| `attempts_per_stage` | reviews a stage gets to pass | 3 (Default) |
| `failed_steps_before_rereview` | failed steps in a row before the current solution is measured again | 3 (Default) |
| `rereviews_before_stuck` | re-reviews in a row, each followed by failures, before the search is stuck | 2 (Default) |
| `steps_without_new_best` | scored steps in a row with no new best before the search stops | 10 (Default) |
| `calibration_steps` | scored steps in a calibration run | 20 (Default) |
| `calibration_draws` | draws the calibration run's last model is measured on, for the noise | 5 (Default) |
| `final_rescores` | extra side-by-side measurements of current and best when they differ | 3 (Default) |
| `weights.severity` | what each severity adds to energy | Open |
| `weights.size` | what the model's size adds to energy | Open, small |

## Open questions

**Open**, named by the owner and undecided:

- **The weights.** Severity weights, the size weight, and how size is counted.

**Default**, recommended and not confirmed:

- Current and best take the findings from each new measurement of their model, including on a discard.
- The parameters marked Default in the table.
- The candidate's layout, the empty model, and how a finding's target is written ([The candidate model](#the-candidate-model)).
- What a write-up is, and that it passes the candidate's checks ([What a write-up is](#what-a-write-up-is)).
- The calibration run ([Calibrating the thresholds](#calibrating-the-thresholds)).
- What each failure does ([When something fails](#when-something-fails)), and checkpoints after each stage and measurement.
- The gate's test command, what weakens a check, and failing an empty change ([The gate](#the-gate)); the diff format.
- Treating an unoffered finding id as an invalid response; refusing a run whose draws could come up short.
- The `severity` fragment and the triager's three tests.

**Unspecified:** nothing right now. The text of the other fragments, the job frames, the role briefs and the checklists is written with the code, in the shape [Prompts](#prompts) gives.
