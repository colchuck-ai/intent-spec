# Experiment protocol

- **Status:** draft. It must be complete and approved before the first build run, since the reserved sets, the answer keys and the analysis plan are fixed in step 0 ([`experiment.md`](../experiment.md#procedure)).
- **Decisions:** [ADR-008](../../docs/decisions/008-plain-threshold-annealing.md), [ADR-009](../../docs/decisions/009-experiment-outline.md)
- **Scope:** the detail of the [experiment's](../experiment.md) procedure: the parts of step 0 that belong to the experiment, and steps 2 to 6. The question and the hypothesis are in [`experiment.md`](../experiment.md). Step 1, building the models, is in [`build-protocol.md`](build-protocol.md).

## Reserved products

`anneal prepare` reserves two sets of products before it pins the build's pool ([build protocol, Inputs](build-protocol.md#inputs)), each drawn with its own random seed and spread across tags:

- The **test set**, on which the hypothesis is tested (steps 2 to 5).
- The **selection set**, on which the model to ship is chosen (step 6).

Both are pinned in `inputs.json` and excluded from every run's draws, so no author, reviewer or fixer ever sees them. Each set's size comes from the [analysis plan](#analysis-plan), which is why the plan is fixed before `anneal prepare` runs.

## Tasks

A task asks the task agent about one product, or asks it to make something from one product. There are two kinds:

- **Understanding tasks.** Questions about the product's intent with known answers: who must approve dropping a control, which threats apply to a data flow, which outcomes a container serves, what a function's recovery objective is. Answers are scored mechanically where the answer is a name or a set.
- **Building tasks.** The agent does a piece of work on the product: a threat model for a new feature, a monitoring plan, a design note for a new capability, a security review of a proposed change, a change proposal routed to the right approvers, a recovery plan. The output is a plain document, never one in an anchor's format or the model's, since a condition that already holds such a document for the product could copy it instead of doing the task.

Each task is tagged with the disciplines it needs. A **cross-discipline** task needs two or more, such as which approver signs off a change that weakens a control mitigating a threat on a data flow. The hypothesis predicts the model's advantage over Anchors is largest on these ([`experiment.md`](../experiment.md#hypothesis)), so the suite has enough of both kinds to compare them.

The task suite is written once, for any product, in `experiment/materials/tasks/`. Each task's instance for a test-set or selection-set product gets an answer key.

## Answer keys

Answer keys are written from the product's sources alone, in step 0, before any build run starts, so no one writing them has seen a model. An LLM call kept apart from the build and the task agent drafts each key from the sources, and the owner checks a random sample of them against the sources. The share the owner had to correct is reported with the results. A key lists the answer, or for a building task what a complete output must contain, with the source files that support each part. They live in `experiment/materials/answer-keys/` and are hashed into the experiment's pins. A key that turns out to be wrong after step 0 is corrected, and the correction is reported with the results.

## Conditions

Every task runs in four conditions. What changes between them is the material the task agent gets on top of the product's sources:

| Condition | The task agent gets | Prepared by |
|---|---|---|
| **Sources** | the product's pinned sources | nothing |
| **Summary** | the sources, plus a plain-prose account of the product's intent | one preparer call, with no framework |
| **Anchors** | the sources, plus one write-up per anchor, each in that anchor's own form, and the anchor readings | one preparer call per anchor, with that anchor's reading |
| **Model** | the sources, plus one write-up in the model's format, and the model itself | the build protocol's author, with a run's output |

Sources and Anchors are the hypothesis's two baselines. Summary is a control. A write-up is the product already digested by someone, and an agent may do better with any digest than with raw files. Without Summary, a win for Model over Sources could be a win for digestion alone. Each comparison isolates one thing:

| Comparison | What it tests |
|---|---|
| Model against Sources | whether the model helps at all (baseline 1) |
| Model against Anchors | whether one unified model helps more than the same frameworks used separately (baseline 2, the main question) |
| Summary against Sources | how much of any gain comes from digestion alone |
| Anchors against Summary | how much comes from framework structure, before unification |

### What's held the same

The conditions differ only in the prepared material. Everything else is held the same, and where a choice has to favour one side, it favours the baselines:

- **The task agent.** The same LLM, version, skill, tools and budget in every condition. Its prompt is one template with a slot for the materials. It's told what each document is, but not which condition it's in, what the others get, or what's being tested.
- **The sources.** Every condition has the full pinned sources, so prepared material only ever adds. An agent can always check a write-up against the ground truth, and a bad write-up costs it time, not the answer.
- **The framework knowledge.** Anchors preparers get the same anchor readings from [`experiment/materials/anchors/`](../materials/anchors/README.md) that the build's personas carry. So the Anchors and Model conditions draw on the same frameworks, and differ in whether those frameworks are unified. Each also gets the definition of its own format: Anchors the fourteen readings, Model the model.
- **The preparation.** Every preparer call uses the same LLM, sees only the product's sources (and its one framework, if it has one), and has the same budget as the build's author call. The Anchors condition gets fourteen calls to the Model condition's one. That favours the baseline, which is the safe direction.
- **The form of each anchor write-up.** An anchor with its own machine format is written in it: OSCAL and OpenSLO as their own documents. The rest are written as structured documents that follow the anchor reading's items. No anchor write-up refers to another, since that would be a first step toward unifying them.
- **The model write-up.** It's written by the build protocol's author skill, unchanged, against the run's output, and it must pass `make test` as in a measurement. A write-up that still fails is used as it is, and its failure is recorded: that's a property of the model, not of the experiment.
- **Isolation.** Every preparer and task call runs in a nono sandbox with only its bundle, like the build's agents, and no web access. The task agent can't fetch the product's docs or a framework's.

Materials are prepared once per product and condition, then frozen, so every trial of every task in that condition sees the same documents. The size of each condition's materials, in tokens, is recorded and reported beside the scores. Anchors will be by far the longest. That's a real cost of using frameworks separately, so it isn't trimmed to match.

### One arm per run

The build runs K replicates and ends with K outputs. Each output is its own Model arm, with its own write-ups. The hypothesis is about what the method produces, so it's judged on every arm, never on the best one: picking the best arm on the test set and then reporting its score there would inflate it. Choosing which model to ship is a separate decision, made on the selection set ([Choosing the model to ship](#choosing-the-model-to-ship)).

## Trials

Each task on each product runs as several independent trials in each condition and arm, each a fresh call. The number of trials is set by the [analysis plan](#analysis-plan). Trials of one task are scored separately, and their spread is reported.

## Scoring

A score must not reward the format of one condition:

- Understanding answers are scored against the answer key, mechanically where the answer is a name or a set.
- Building outputs are scored on coverage against the answer key, traceability to the product's sources, and a short rubric.
- Traceability counts citations to the product's sources, never to model items, since only the Model condition has model items to cite.
- The rubric is scored by a **judge**: an agent kept apart from the build's panel, with its own skill, calibrated in step 0 on outputs with known defects, like the personas in the build ([Calibrating the personas](build-protocol.md#calibrating-the-personas)).
- The judge sees outputs with the condition hidden, and anything in an output that names its condition is removed first.

## Analysis plan

The plan is fixed in step 0, before any build run starts, and the results are reported against it. A change after step 0 bumps this protocol's version and is reported with the results. The power estimate and the sizing rule are in [`power.py`](power.py), which the numbers below come from.

### Metrics

Every trial gets a score from 0 to 1.

- **Understanding.** An answer that's one name scores 1 if it matches the key after normalizing case, spacing and aliases the key lists, and 0 otherwise. An answer that's a set scores its F1 against the key's set.
- **Building.** The mean of three parts, each from 0 to 1: **coverage**, the share of the key's required items the output contains; **traceability**, the share of the items it covers that cite a source file supporting them; and the **rubric**, scaled to 0 to 1. The judge decides coverage and traceability item by item against the key, and scores the rubric.
- A trial whose output is missing, malformed or over budget scores 0. That's the task agent's failure in that condition. A trial lost to an infrastructure failure, such as an API error or a sandbox that doesn't start, is run again.

A task's score is the mean of its trials. A product's score in a condition or arm is the mean of its tasks' scores. The suite gives every product the same number of understanding and building tasks, so the two kinds weigh the same.

### Comparisons and tests

The unit of analysis is the product. Every comparison is paired: for each test-set product, the difference between its scores in the two conditions, so a product that's hard for every condition doesn't count against any of them.

| Comparison | Role | Test | Counts as a win |
|---|---|---|---|
| each Model arm against Anchors | primary, baseline 2 | one-sided paired t-test on the product differences | p < 0.05 for **every** arm |
| each Model arm against Sources | primary, baseline 1 | the same | p < 0.05 for **every** arm |
| cross- against single-discipline, per arm | secondary | one-sided paired t-test on each product's (Model minus Anchors on cross-discipline tasks) minus (Model minus Anchors on single-discipline tasks) | p < 0.05 for every arm |
| Summary against Sources, Anchors against Summary | decomposition | estimate with a two-sided 95% interval | none: reported, not tested |

- **How arms are combined.** The hypothesis holds only if every one of the K arms beats both baselines, six tests with K = 3. Since all of them must pass, each is run at 0.05 with no correction for multiplicity (an intersection-union test): the chance of a false claim is no more than 0.05. One lucky run can't carry the claim, and a single run that fails refutes it, as reported for each arm.
- **The effect size that matters** is 0.10: ten points of task score, the mean product difference between Model and Anchors. The sample is sized to detect it. A smaller effect may still pass the test, and its size is reported, but the plan doesn't promise to find one. Every comparison is reported with its estimate and a 95% interval, every arm on its own.
- **Cross-discipline.** The prediction holds if every arm passes. The test is powered for an extra advantage of 0.10 on cross-discipline tasks, not 0.05 (below). If the model beats Anchors overall but every arm's cross-discipline estimate is below zero, the conclusion says the gain isn't coming from unification, as the [hypothesis](../experiment.md#hypothesis) says.
- **Robustness.** A Wilcoxon signed-rank test is reported beside each t-test. If the two disagree, that's reported, and the t-test decides. Each kind of task, understanding and building, is also reported on its own, without a test.
- **Corrected answer keys.** If a key is corrected after step 0, every condition is scored again with the corrected key, and both scores are reported. The corrected score decides.

### Sample

Each product's materials are prepared once, so a write-up that suits a product well or badly moves every task on it. Under any plausible noise, the number of products sets the power, and trials barely do: at a fixed cost of about 2,900 task calls, 8 products with 20 tasks and 3 trials give 0.39 power that all three arms beat Anchors, and 24 products with 10 tasks and 2 trials give 0.90. So the plan spends on products.

- **Tasks per product:** 12, half understanding and half building, and within each kind half cross-discipline.
- **Trials per task:** 2, enough to report the spread of a task's trials.
- **Test set:** set by the pilot (below), from 20 to 40 products. At the assumed noise (a product's SD 0.08, a task's 0.15, a trial's 0.15), 20 products give 0.85 power that all three arms beat Anchors by 0.10. An effect of 0.05 would need well over 40, which the answer keys can't afford.
- **Selection set:** 8 products. At the assumed noise, 8 products choose the truly best of three arms 96% of the time when it leads by 0.10, and 77% when it leads by 0.05.
- **Cross-discipline power:** at 24 products, the secondary test finds an extra 0.10 on cross-discipline tasks 93% of the time, and an extra 0.05 46% of the time. It's reported with that caveat.

### The pilot

The noise above is assumed. A pilot in step 0, after the task suite is written and the judge calibrated, and before `anneal prepare`, measures it:

1. Four products are drawn from the build's pool with a seed of their own, spread across tags. They aren't reserved: no model is involved, so the build may draw them later.
2. Their answer keys are written as for the reserved sets, and the full suite runs on them in Sources, Summary and Anchors, two trials each. No model exists yet, so the spread between those three conditions stands in for the spread between Model and Anchors.
3. `power.py pilot` estimates the three SDs from the scores. For each, the larger of the estimate and the assumed value is used, since four products can't measure a product's SD well, and the test set is the smallest of 20, 24, ... 40 products whose simulated power that all three arms win reaches 0.80.
4. If even 40 products fall short, the power at 40 is reported to the owner, who decides whether to go on at 40 or narrow the experiment, before `anneal prepare` runs. Either way the decision is recorded with the results.

The pilot also tries the whole task pipeline, the preparers, the task agent and the judge, before the reserved sets are drawn. Its scores are never pooled with the test set's.

### Cost

With K = 3, the test set costs products × 12 tasks × 2 trials × 6 conditions and arms in task calls (2,880 at 20 products, 5,760 at 40), plus 17 preparer calls per product, plus a judge call per building trial. The selection set adds 8 × 12 × 2 × 3 = 576 task calls. The answer keys, one per task per product across the pilot and both sets, are 384 at 20 test products and 624 at 40.

## Choosing the model to ship

Step 6 runs the same tasks, in the Model condition only, for every arm on the selection set. The arm that scores highest is the candidate, and the owner approves the spec that ships. Because the selection set is separate from the test set, choosing the best arm doesn't inflate the scores the hypothesis is judged on.

## Limits

These go into the conclusion's threats to validity:

- **One preparation per product.** A bad write-up in one condition affects every trial on that product. More products, not more preparations, is the remedy.
- **The LLM may know the product.** The reserved products are public, and the task agent may have seen them in training. That helps every condition equally, but it shrinks the room for any material to help.
- **One task agent.** The results hold for the task agent's LLM. Another LLM may gain more or less from the same materials.
