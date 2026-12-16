# intent-spec

A unified data model for describing a product's intent across product management, engineering, security, privacy, governance, risk and compliance, and operations, published as a versioned, language-agnostic spec: a JSON Schema for syntax, a rule catalog for semantics, and a conformance suite that pins both down.

**Status (December 2026): restarting.** The first experiment (an ERD-based model annealed over two rounds) is archived under the git tag `archive/erd-model`. The second starts from an empty model and is being set up; the plan is the beads epic `is-7zz` (`bd show is-7zz`).

## The experiment

**Question.** Can an agent-run search, starting from nothing but established models, build one unified model of product intent that generalizes to products it has never seen?

**Method.** Simulated annealing (threshold accepting). Each round draws an unseen open-source product as a probe, an agent models it, and a panel of reviewer personas files findings against the model. Accepted findings become moves, and a deterministic harness keeps or discards each move by its change in energy. Every agent runs in its own sandbox with only its model provider and the context it needs, and every round is recorded so it can be audited and replayed.

![A cost curve with a shallow local minimum and a deeper global minimum.](docs/minima.svg)

**Anchors.** The model starts empty and draws on eleven established models, each pinned to a version: Ulwick's Outcome-Driven Innovation (product); C4 and DFD3 (engineering); STRIDE and NIST SP 800-30 (security and risk); LINDDUN (privacy); ComplianceForge HCGF and NIST OSCAL (GRC); OpenSLO and NIST SP 800-34 (operations and continuity); RACI (accountability).

**Goals.** The model should be simple, complete, accurate (faithful to its anchors), composable, agent-friendly, and accountable (every piece of intent has an owner, and a change request reaches everyone who must review it).

## Invariants

Creating, changing or deleting an invariant needs a human decision. IDs are never reused.

- **INV-1. Intent only.** The model describes what a product is meant to be, never what is observed at runtime.
- **INV-2. Two layers of checks.** The schema checks syntax and the rules check semantics. Every rule has an ID, a severity, a statement and a hint. Every invalid case in the conformance suite names the rule ID or schema path it breaks.
- **INV-9. Established models are the anchors.** When a design question turns on principle, the answer starts from what the anchor says and why.
- **INV-10. Every change earns its place.** Every addition is justified by an example that needs it. Departing from an anchor needs review: it's declared with its reason and weighted heavily, so it's accepted only when unification is worth the cost.
- **INV-12. Each concept exists once.** When two disciplines mean the same thing, they use the same entity; when they mean different things, the model names the difference.
- **INV-14. Change requests and decision records.** The model always has a way to propose a change to a product's intent and to record a decision about it, each linked to the items it touches.

INV-3, INV-7 and INV-13 (how items are stored, referenced and identified) were released to the search in v2. The full list, with what was released and retired, is in [`docs/invariants.md`](docs/invariants.md); the reasons for the restart are in [ADR-001](docs/decisions/001-fresh-start-from-anchors.md).

## Repository

- `experiment/`: the annealing harness, reviewer personas, prompt and probe snapshot (being rebuilt)
- `docs/decisions/`: decision records (numbering restarted at 001 for v2)
- `docs/invariants.md`: the invariants and their status
- `docs/journal.md`: how the model was built, and why it changed

## License

GPL-3.0. The probe snapshot is from awesome-selfhosted-data (CC BY-SA 3.0).
