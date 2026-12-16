# Invariants

An invariant is a line every version of the model keeps. It settles disputes ahead of time and marks what the search may not change. Creating, changing or deleting an invariant needs a human decision, and IDs are never reused.

## Kept

These define the experiment:

- **INV-1. Intent only.** The model describes what a product is meant to be, never what is observed at runtime. Detecting drift between intent and reality, and compiling intent into a running product, are out of scope.
- **INV-9. Established models are the anchors.** The eleven pinned anchors (see `anchors/`) are the source the model draws from. When a design question turns on principle, the answer starts from what the anchor says and why.
- **INV-10. Every change earns its place.** Every addition is justified by an example that needs it. Departing from an anchor needs review: it's declared with its reason, reviewed like any other change, and weighted heavily, so it's accepted only when unification is worth the cost of leaving a model people already know. (Amended 2026-12-16 by human decision: a departure no longer needs a human decision of its own.) Simplicity alone is never reason enough.
- **INV-12. Each concept exists once.** Every discipline shares one model, and their items link to each other directly. When two disciplines mean the same thing, they use the same entity. When they mean different things, the model names the difference.

- **INV-14. Change requests and decision records.** The model always has a way to write a change request (a proposed change and the items it touches) and a decision record (what was decided and why, linked to the items it's about). The search may grow and restructure them but never remove either one. (Created 2026-12-16 by human decision, [ADR-004](decisions/004-seed-change-requests-and-decision-records.md).)

This defines the deliverable's form:

- **INV-2. Two layers of checks.** The schema checks syntax and the rules check semantics. Every rule has an ID, a severity, a statement and a hint, and reports each problem at a JSON pointer. Every invalid case in the conformance suite names the rule ID or schema path it breaks.

## Released to the search

How items are stored, referenced and identified is left to the annealing search in v2 ([ADR-001](decisions/001-fresh-start-from-anchors.md)). The v1 wording is in the tag `archive/erd-model`.

- **INV-3.** Flat maps, stable pointers.
- **INV-7.** One way to refer to anything.
- **INV-13.** Every item has a stable identity.

## Retired

INV-4, INV-5, INV-6, INV-8 and INV-11 were retired during v1; see `docs/journal.md`.
