# B3: Where a new capability would go

- **Kind:** building
- **Disciplines:** architecture
- **Output:** a Markdown document
- **Slots:** `{capability}`: a capability the product doesn't have that would touch more than one of its parts, such as full-text search, exporting all of a user's data, or background import from another service. The drafter picks one the product lacks and that its open issues mention if they mention any.

## Prompt

{product} wants to add {capability}. Write a short design note for the contributor who'll build it: which existing parts of the product it would change and how, whether it needs a new part (a worker, a store, an outside service) and why, how the parts would talk to each other, and what existing code it should reuse. Cite the product's source files for every existing part, interface and piece of code you mention.

## Key

- The existing parts the capability must touch, as in [U1](u1-containers.md)'s key, and the modules within them, with files.
- The interfaces between parts it would use or change (an API, a queue, a shared store), with files.
- Whether a new part is needed, with the reason, or that one could be argued either way.
- The existing code that should be reused, if any.

## Scoring

Coverage is the share of the key's parts, modules, interfaces and reusable code the note names. Traceability is as in [Metrics](../../procedure/experiment-protocol.md#metrics).

## Rubric

1. The design fits how the product is actually built, not a generic architecture.
2. The parts' responsibilities stay where the product puts them.
3. Each new part is justified, and none is added that the product's existing parts could do.
4. A contributor could start from this note.
