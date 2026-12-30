# Invariants

An invariant is a line every version of the model keeps. It settles disputes ahead of time and marks what building the model may not change. Creating, changing or deleting an invariant needs a human decision, and IDs are never reused. An ID is `INV-` and a three-letter code.

## Defining the model

- **INV-INT. Intent only.** The model describes what a product is meant to be, never what is observed at runtime. Detecting drift between intent and reality, and compiling intent into a running product, are out of scope.
- **INV-ANC. Established models are the anchors.** The fourteen pinned anchors (see [`materials/anchors/`](../materials/anchors/README.md)) are the source the model draws from. When a design question turns on principle, the answer starts from what the anchor says and why.
- **INV-ERN. Every change earns its place.** Every addition is justified by an example that needs it. A departure from an anchor is weighed like any other finding, so it's kept only when unification is worth the cost of leaving a model people already know. Simplicity alone is never reason enough.
- **INV-ONE. Each concept exists once.** Every discipline shares one model, and their items link to each other directly. When two disciplines mean the same thing, they use the same entity. When they mean different things, the model names the difference.

## Defining the deliverable's form

- **INV-CHK. Two layers of checks.** The schema checks syntax and the rules check semantics. Every rule has an ID, a severity, a statement and a hint, and reports each problem at a JSON pointer. Every invalid case in the conformance suite names the rule ID or schema path it breaks.

## Left open

How items are stored, referenced and identified is not an invariant. It is left open.
