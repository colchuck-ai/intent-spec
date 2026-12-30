# Invariants

An invariant is a line every version of the model keeps. It settles disputes ahead of time and marks what building the model may not change. Creating, changing or deleting an invariant needs a human decision, and IDs are never reused.

## Defining the model

- **INV-1. Intent only.** The model describes what a product is meant to be, never what is observed at runtime. Detecting drift between intent and reality, and compiling intent into a running product, are out of scope.
- **INV-9. Established models are the anchors.** The fourteen pinned anchors (see [`materials/anchors/`](../materials/anchors/README.md)) are the source the model draws from. When a design question turns on principle, the answer starts from what the anchor says and why.
- **INV-10. Every change earns its place.** Every addition is justified by an example that needs it. A departure from an anchor is weighed like any other finding, so it's kept only when unification is worth the cost of leaving a model people already know. Simplicity alone is never reason enough.
- **INV-12. Each concept exists once.** Every discipline shares one model, and their items link to each other directly. When two disciplines mean the same thing, they use the same entity. When they mean different things, the model names the difference.

## Defining the deliverable's form

- **INV-2. Two layers of checks.** The schema checks syntax and the rules check semantics. Every rule has an ID, a severity, a statement and a hint, and reports each problem at a JSON pointer. Every invalid case in the conformance suite names the rule ID or schema path it breaks.

## Not invariants

- **INV-3** (flat maps, stable pointers), **INV-7** (one way to refer to anything) and **INV-13** (every item has a stable identity) are released: how items are stored, referenced and identified is left open.
- INV-4, INV-5, INV-6, INV-8, INV-11 and INV-14 are retired.
