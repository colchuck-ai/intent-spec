# ADR-003: What v3 carries over from v2

- **Status:** accepted (2026-12-30, owner)
- **Date:** 2026-12-30
- **Tracking:** `is-bi0.3`

## Context

v3 restarted on 2026-12-25 with LangChain and LangGraph. v2 is kept under the tag `archive/anneal-v2` as reference material ([ARCHIVE.md](../../ARCHIVE.md)). Some of it is the method, which v3 replaces. The rest is input that any method needs: the frameworks the model draws from, the products it is tried on, and the tasks it is tested with. Writing that input again would cost weeks and gain nothing. This record sorts v2 into three groups: what v3 copies onto `main`, what it reads as reference without copying, and what it drops.

## Decision

### 1. Copied onto `main` as v3 input

| v2 path | v3 path | Note |
|---|---|---|
| `experiment/materials/anchors/` | [`materials/anchors/`](../../materials/anchors/README.md) | The fourteen anchor readings. |
| `experiment/materials/products/products-2026-10-08.json` | `materials/products/` | The awesome-selfhosted-data snapshot. |
| `experiment/materials/tasks/` | [`materials/tasks/`](../../materials/tasks/README.md) | The twelve tasks (U1–U6, B1–B6). |
| `docs/invariants.md` | [`docs/invariants.md`](../invariants.md) | The kept invariants only, with their statements unchanged and new IDs: INV-1 is INV-INT, INV-2 is INV-CHK, INV-9 is INV-ANC, INV-10 is INV-ERN, INV-12 is INV-ONE. |

The copies stand on their own and don't refer back to v2. To get there, the copying did the following:

- It dropped the anchor readings' `Bead` fields, and every link or mention of a v2 ADR.
- It made the method-specific wording neutral. "Left to the search" became "left open", and the persona panel became "a review".
- It made the task suite self-contained. It no longer links to the v2 experiment protocol. The scoring rules the tasks use (exact match and F1 for understanding answers; coverage, traceability and rubric for building tasks) are now stated in the tasks README. Mentions of the pilot, test set, selection set and arms are gone.

Invariants are identified by three-letter codes, not numbers (owner, 2026-12-30). The released and retired numbered IDs (INV-3 to INV-8, INV-11, INV-13, INV-14) are dropped; how items are stored, referenced and identified stays open.

The meaning of the items, tasks and invariant statements is unchanged, with one exception. The owner amended INV-ERN (2026-12-30) to drop "caught by the persona that speaks for that anchor". A departure is now "weighed like any other finding", and how a departure is caught is left to the decision about how v3 reviews the model.

### 2. Kept as the question, method to be redone

v3 keeps v2's question and hypothesis (v2 `experiment/experiment.md`, sections Question and Hypothesis):

- **Question.** Does giving an agent a product's intent in one unified model help it understand a product it hasn't seen, and build from it, compared with the product's sources alone, or with the established frameworks of each discipline used separately?
- **Hypothesis.** An agent given the model does better than one given (1) the sources alone and (2) the sources plus one write-up per anchor and the anchor readings. The advantage over (2) is larger on cross-discipline tasks than on single-discipline ones.

The method is not carried over. That covers the analysis plan (delta 0.10, intersection-union paired t-tests), the power estimate (`power.py`), the pilot and the sizes of the test and selection sets. v3 designs these again, around LangSmith datasets and experiments, before any measured run.

### 3. Read as reference, not copied

- **The persona skills** (`experiment/materials/skills/`: fourteen reviewer personas and the author, reviewer, architect, fixer, checker and chronicler roles). v3 writes its own prompts and reads these while doing it. They are built around the annealing protocol, its finding weights and its JSON output schemas.
- **The reference checker** (`reference/`: `check.py`, `load.py`, `resolve.py`, `rules.py`, and the case and catalog schemas). It shows one way to meet INV-CHK and is a starting point if v3 writes one.
- **The v2 experiment protocol** (`experiment/procedure/experiment-protocol.md`). It is the source for the conditions, scoring and answer keys that v3 redesigns.

### 4. Dropped

- The `anneal` program and its tests (`experiment/procedure/anneal/`, `experiment/procedure/tests/`).
- The build protocol: threshold annealing, the cooling schedule, the architect role and the energy function (`experiment/procedure/build-protocol.md`, `docs/cooling.svg`, `docs/minima.svg`).
- The calibration cases (`experiment/materials/calibration/`), which all test the architect role.
- `experiment/materials/config.json`, `docs/journal.md`, and the empty draft model and conformance suite (`model/draft/`, `tests/draft/`).
- v2's ADR-001 to ADR-012. They record v2's decisions and bind nothing in v3. The beads memories they produced are kept in [ARCHIVE.md](../../ARCHIVE.md).

## Options considered

- **Name the inputs here and copy each one when a bead first needs it.** This keeps `main` small, but it leaves the inputs out of view while v3's method is being designed around them. Not chosen: the owner preferred to copy them now.
- **Copy the persona skills and adapt them.** This is faster to start, but it would carry the annealing protocol's shape into v3's prompts. Not chosen.
- **Carry the whole v2 experiment design.** This would tie v3 to a power estimate and test procedure built for the annealing runs. Not chosen: v3 keeps the question and redoes the method.
