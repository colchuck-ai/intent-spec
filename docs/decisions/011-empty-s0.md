# ADR-011: S0 is an empty schema and an empty rule catalog, with no envelope

- **Status:** accepted (2026-12-19, owner)
- **Date:** 2026-12-19
- **Tracking:** `is-7zz.7`
- **Amends:** [ADR-001](001-fresh-start-from-anchors.md) point 1 (S0 has no envelope: no `id`, `version`, `intentSpec` or `imports`). ADR-001 point 5 is unchanged: the spec is versioned by directory, and resolution is its own phase before the rules.

## Context

ADR-001 gave S0 the document envelope `id`, `version`, `intentSpec`, `imports`, and ADR-005, ADR-008 and the build protocol carried it forward. All four came from v1, and no v2 decision argued for any of them. Building the instrument (`is-7zz.7`) put each to the test INV-10 sets every other construct: does a write-up need it?

- **`imports`.** In v1, ADR-002 (tag `archive/erd-model`) built the resolution phase around it, after the Rego spike lost imports of imports. Its one v2 reason was ADR-001's `accountable` goal, a change routed "across imports" by the routing exercise, which ADR-008 cut. An author writes one product as one document, with nothing in its bundle to import. It also needs a reference syntax, so S0 had to carry a `$defs/reference` entry and a reference parser, which pre-decides what ADR-001 point 7 leaves to the search.
- **`intentSpec`.** v1 ADR-001 point 4 paired it with versioning by directory, so a checker knows which version's schema to apply once `v1/` sits beside `draft/`. Through the whole experiment there is only `draft`, so the schema pins it to one constant that every author copies and nothing reads. It matters at the v1 cut, which is owner work after the experiment, not the search's.
- **`id` and `version`.** A write-up is one document checked on its own. Nothing in a measurement looks a document up by id or compares two versions of it.

None of them could ever be earned by a finding during the experiment, and no persona speaks for them: the operations skill leaves OpenSLO's own envelope to the search as names and syntax. They stayed out of `excess` findings only because simplicity-advocate exempted the envelope. Together they cost 2.5 of size (four properties and a definition) before any finding asked for them.

## Decision

1. **S0 is a schema that defines nothing and an empty rule catalog.** The schema is an object with no properties and no others allowed, so the only valid document is empty, and an author lists everything a product's sources say as what the model couldn't express. The envelope, `$defs/reference` and the reference parser are gone, and so is simplicity-advocate's exemption for the envelope.
2. **Resolution stays a phase.** The reference checker still resolves a document before the rules run, and `tests/draft/resolution/` stays, empty. Until a fix defines resolution, it returns the document unchanged.
3. **Versioning stays by directory.** The model's files sit under `draft/` (`model/draft/schema/`, `model/draft/rules/`, `tests/draft/`). A field by which a document names its spec version is added at the v1 cut, outside the search.
4. **Any of them can come back like anything else.** If a write-up needs an identity, a version or imports (the `composable` goal; governance's check that roles declared once reach the items of another document), a finding with write-up evidence asks for it, and a fix adds it.
5. **The protocol becomes 3.1.0.** The build protocol, the author, agent-user and simplicity-advocate skills no longer name an envelope. The author skill's rule for fields about the document itself stays, for when the search adds some.

## Options considered

- **Keep the envelope as ADR-001 had it.** It's the only part of S0 no finding earned and no write-up uses, and it costs size and a reference syntax from the first measurement.
- **Drop only `imports`.** It removes the reference syntax, but leaves three fields that no finding can earn either, held in place by an exemption.
- **An empty schema that allows anything.** Authors could then write what they like and pass `make test`, which hides from the panel what the model can't say. Allowing nothing makes every product's content a `cannot_express` entry until the model can hold it.
- **Drop resolution too.** Resolution costs no size and holds no syntax, and ADR-001 point 5 keeps it as part of the deliverable's form. Keeping the step means a fix that adds references or imports has a place to put them.

## Consequences

- S0's size is 0, and its first measurement's write-ups are empty. The first findings are all gaps, which is what "nothing is seeded" means.
- Reference syntax and document identity are wholly the search's. The first fix that adds a reference also decides how references are written and where they're parsed.
- The v1 cut has one more job: adding a field that names the spec version.
- Done before any run. No build run has started, so the change doesn't restart anything.
