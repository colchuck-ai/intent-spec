# Does one unified model of product intent help agents work on a product they haven't seen?

- **Status:** designing. Nothing has run yet.
- **Decisions:** [ADR-009](../docs/decisions/009-experiment-outline.md)

This repository's goal is the [model](../README.md): one data model of product intent across product management, engineering, security, privacy, governance, risk and compliance, and operations. This experiment is here to show whether the model is worth using.

## Question

Does giving an agent a product's intent in one unified model help it understand a product it hasn't seen, and build from it, compared with the product's sources alone, or with the established frameworks of each discipline used separately?

Whether a unified model can be built isn't part of the question. The [build](procedure/build-protocol.md) ends on one by construction, and its own measure, the panel's findings, only says the panel is satisfied. The question is whether the model is useful. The subjects are agents. People aren't tested.

## Hypothesis

An agent given a product's intent in the unified model understands the product and builds from it better than an agent given:

1. **no model**: the product's sources alone, and
2. **the established frameworks used separately**: the sources, plus one write-up of the product in each of the thirteen [anchors](materials/anchors/README.md), and the anchor readings.

**Why.** No single framework covers a whole product. The frameworks were written separately, so they overlap and use different words for the same things. With the sources alone, an agent has to find the intent itself: owners, threats, recovery objectives and controls are spread across code and docs, or never written down. With the frameworks used separately, the intent is written down, but in thirteen documents that don't refer to each other. A question that crosses disciplines, such as who must approve a change that weakens a control mitigating a threat on a data flow, means joining them by hand, through terms that don't match. The unified model states each concept once and links across disciplines directly ([INV-12](../docs/invariants.md)), so the join is already made.

So the hypothesis also predicts where the gain is largest: **the model's advantage over the frameworks used separately is larger on cross-discipline tasks than on single-discipline ones.** If the model wins only on single-discipline tasks, the gain isn't coming from unification.

## Materials

| Material | Where | State |
|---|---|---|
| Anchor readings: the thirteen frameworks, pinned and read into numbered items | [`materials/anchors/`](materials/anchors/README.md) | 11 of 13 written; PEP 1 and MADR to write |
| Product snapshot: awesome-selfhosted-data at a pinned commit | `materials/products/products-2026-10-08.json` | in place |
| Pinned inputs: the build's pool, the test set and the selection set, each product at a commit | `materials/products/inputs.json` | written by `anneal prepare` in step 0 |
| Build skills: the panel's personas and the author, fixer, checker and chronicler roles | `materials/skills/` | to write |
| Experiment skills: the Summary and anchor preparers, the task agent and the judge | `materials/skills/` | to write |
| Task suite: understanding and building tasks, tagged by discipline | `materials/tasks/` | to write |
| Answer keys, written from sources alone | `materials/answer-keys/` | to write in step 0 |
| Format validators for building tasks (OpenSLO, OSCAL and the like) | pinned in `materials/config.json` | to choose |
| LLMs for the build's agents, the preparers, the task agent and the judge | pinned in `materials/config.json` | to choose |
| `anneal`: the program that runs the build and the experiment's calls | `procedure/anneal/` | to write |
| nono, the sandbox every agent runs in | pinned in `materials/config.json` | to pin |
| Parameters: every tunable number | `materials/config.json` | holds only the protocol version |

## Procedure

0. **Prepare.** Before any build run starts:
   1. Fix the [analysis plan](procedure/experiment-protocol.md#analysis-plan): the metrics, comparisons and what counts as a win.
   2. Write the task suite and calibrate the judge ([Scoring](procedure/experiment-protocol.md#scoring)).
   3. Run the [pilot](procedure/experiment-protocol.md#the-pilot) on four products from the build's pool. It sets the size of the test set from the noise it measures.
   4. Run `anneal prepare`, which reserves the two sets, pins every product and writes `inputs.json` ([Inputs](procedure/build-protocol.md#inputs)).
   5. Write the answer keys from the reserved products' sources ([Answer keys](procedure/experiment-protocol.md#answer-keys)).
   6. Calibrate the personas ([Calibrating the personas](procedure/build-protocol.md#calibrating-the-personas)).
   7. Do the build's dry run, which sets the last build parameters ([Dry run](procedure/build-protocol.md#dry-run)).
1. **Build K models** by simulated annealing, following the [build protocol](procedure/build-protocol.md). Each run's output is one model.
2. **Prepare the conditions** for every test-set product: a Summary, the thirteen anchor write-ups, and one model write-up per run ([Conditions](procedure/experiment-protocol.md#conditions)).
3. **Run the tasks** in every condition and arm, several trials each ([Trials](procedure/experiment-protocol.md#trials)).
4. **Score** the outputs against the answer keys, with the condition hidden from the judge ([Scoring](procedure/experiment-protocol.md#scoring)).
5. **Analyze** the scores by the plan fixed in step 0.
6. **Choose the model to ship** on the selection set, and the owner approves it ([Choosing the model to ship](procedure/experiment-protocol.md#choosing-the-model-to-ship)).

Steps 0 and 2 to 6 are set out in the [experiment protocol](procedure/experiment-protocol.md). Step 1 is set out in the [build protocol](procedure/build-protocol.md).

## Results

Not yet run.

Everything the procedure records goes in [`results/`](results/): each build run's records in `results/runs/<id>/`, the frozen condition materials in `results/conditions/`, the scores in `results/scores/`, and the analysis in `results/results.md`. The analysis reports each comparison by the plan fixed in step 0, every Model arm on its own, the size of each condition's materials in tokens, and each build run's reason for stopping.

## Conclusion

Not yet written. Once the results are in, it states, for each comparison, whether the win criterion fixed in step 0 was met, and so whether the hypothesis holds. It weighs the threats to validity ([Limits](procedure/experiment-protocol.md#limits)), says what was learned, and records the ship decision.

## Appendix: words this experiment uses

The build's own terms (state, finding, energy, step and the rest) are defined in the [build protocol](procedure/build-protocol.md#words-this-document-uses).

- **Model**: what the build makes and the experiment tests: a JSON Schema, a rule catalog, a conformance suite and a reference checker.
- **Anchor**: one of the thirteen established frameworks the model draws on, pinned and read into numbered items.
- **Test set**, **selection set**: products reserved before any build run and never seen by it. The hypothesis is tested on the test set, and the model to ship is chosen on the selection set.
- **Task**: a question about a product, or something to make from it. The **task agent** does it.
- **Condition**: what the task agent gets on top of the product's sources: nothing (Sources), a Summary, the Anchors' write-ups, or the Model's.
- **Preparer**: the agent that writes a condition's material for one product.
- **Write-up**: one product's intent written down for a condition: in the model's format, in one anchor's own form, or as a summary.
- **Arm**: the Model condition with one build run's output. There are K.
- **Trial**: one fresh run of one task, on one product, in one condition or arm.
- **Answer key**: what a correct answer or a complete output contains, written from the sources alone.
- **Judge**: the agent that scores building outputs against a rubric, kept apart from the build's panel.
- **Owner**: the human who approves the protocols, decides changes to them and to the invariants, and approves the model that ships.

## Appendix: how this experiment changes

The two protocols are versioned. Before step 0 is done, either may change freely. After it, a change to the build protocol takes effect only in a new build run ([Invariant and protocol changes](procedure/build-protocol.md#invariant-and-protocol-changes)), and a change to the analysis plan is reported with the results. Decisions are recorded in [`docs/decisions/`](../docs/decisions/), and the invariants every version of the model keeps are in [`docs/invariants.md`](../docs/invariants.md).
