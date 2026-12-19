# intent-spec

A unified data model for describing a product's intent across product management, engineering, security, privacy, governance, risk and compliance, and operations, published as a versioned, language-agnostic spec: a JSON Schema for syntax, a rule catalog for semantics, and a conformance suite that pins both down.

**Status (December 2026): restarting.** The first attempt (an ERD-based model annealed over two rounds) is archived under the git tag `archive/erd-model`. The second starts from an empty model and is being set up; the plan is in beads (`bd ready`).

## The model

Product intent is what a product is meant to be, never what's observed at runtime. The model is one data model for it, with four parts:

- **`model/`**: the JSON Schema, which fixes the syntax, and the rule catalog, which states the semantic rules.
- **`tests/`**: the conformance suite of valid and invalid cases that pins both down.
- **`reference/`**: a reference checker that runs the rules. It stays in this repository and is never released.

All four run with `make test`. None of them exist yet: the model is built from an empty start by the procedure below.

**Anchors.** The model draws on fourteen established frameworks, each pinned to a version: Ulwick's Outcome-Driven Innovation (product); C4 and DFD3 (engineering); STRIDE and NIST SP 800-30 (security and risk); LINDDUN (privacy); ComplianceForge HCGF and NIST OSCAL (GRC); OpenSLO and NIST SP 800-34 (operations and continuity); RACI (accountability); PEP 1, the Kubernetes Enhancement Proposal process and MADR (change and decisions). Their readings are in [`experiment/materials/anchors/`](experiment/materials/anchors/README.md).

### Goals

The model should be simple, complete, accurate (faithful to its anchors), composable, agent-friendly, and accountable (every piece of intent has an owner, and a change request reaches everyone who must review it).

## How it's built, and why it's worth using

The model is built by an agent-run search (simulated annealing) that starts from nothing but the anchors. That a search ends with a unified model isn't in question. Whether the model is worth using is, so it's tested in an [experiment](experiment/experiment.md): do agents understand and build from a product they haven't seen better with the model than with the product's sources alone, or with the anchors used separately? The search is step 1 of that experiment's procedure ([build protocol](experiment/procedure/build-protocol.md)).

## Invariants

Creating, changing or deleting an invariant needs a human decision. IDs are never reused.

- **INV-1. Intent only.** The model describes what a product is meant to be, never what is observed at runtime.
- **INV-2. Two layers of checks.** The schema checks syntax and the rules check semantics. Every rule has an ID, a severity, a statement and a hint. Every invalid case in the conformance suite names the rule ID or schema path it breaks.
- **INV-9. Established models are the anchors.** When a design question turns on principle, the answer starts from what the anchor says and why.
- **INV-10. Every change earns its place.** Every addition is justified by an example that needs it. A departure from an anchor is caught by that anchor's reviewer and weighed like any other finding, so it's kept only when unification is worth the cost.
- **INV-12. Each concept exists once.** When two disciplines mean the same thing, they use the same entity; when they mean different things, the model names the difference.

INV-3, INV-7 and INV-13 (how items are stored, referenced and identified) were released to the search in v2. The full list, with what was released and retired, is in [`docs/invariants.md`](docs/invariants.md); the reasons for the restart are in [ADR-001](docs/decisions/001-fresh-start-from-anchors.md).

## Repository

- `model/`, `tests/`, `reference/`, `Makefile`: the model (not yet built)
- `experiment/`: the experiment that builds the model and tests whether it's worth using
  - `experiment.md`: question, hypothesis, materials, procedure, results and conclusion
  - `materials/`: anchor readings, the product snapshot, skills, tasks, answer keys and parameters
  - `procedure/`: the build protocol, the experiment protocol, and `anneal`, the program that runs them
  - `results/`: what the runs record
- `docs/decisions/`: decision records (numbering restarted at 001 for v2)
- `docs/invariants.md`: the invariants and their status
- `docs/journal.md`: how the model was built, and why it changed

## License

GPL-3.0. The product snapshot is from awesome-selfhosted-data (CC BY-SA 3.0).
