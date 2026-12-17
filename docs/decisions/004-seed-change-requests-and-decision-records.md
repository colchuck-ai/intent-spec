# ADR-004: Seed S0 with a change request and a decision record

- **Status:** superseded by [ADR-005](005-change-and-decision-anchors.md) (its first consequence, that the anchor readings are inputs beside S0, still stands)
- **Date:** 2026-12-16
- **Tracking:** `is-7zz.21`
- **Amends:** [ADR-001](001-fresh-start-from-anchors.md) point 1, where S0 is the document envelope plus the anchor readings

## Context

ADR-001 starts every run from an empty model, so every element has to be earned by a probe that needs it. That works for the concepts the anchors describe, which the search can discover from evidence. It doesn't work for two things the owner wants every product's document to support, whatever the probes show:

- **Change requests.** Someone modelling Docker Desktop should be able to propose a change to that product's intent and say which items it touches, so it reaches the people who must approve it.
- **Decision records.** The same person should be able to record what was decided about the product and why, linked to the items the decision is about.

These are features of the model for the people who use it, not apparatus of the experiment. No anchor covers decision records. RACI says who must approve a change, but not the change itself or the decision that settled it. Left to the search, both would have to enter as departures, if a probe happened to need them, and the search could remove them again.

## Decision

1. **S0 has two seed elements beside the envelope: ChangeRequest and DecisionRecord.** Every run starts with them, and `make test` passes on S0 with them in it.

2. **A new invariant protects them.** INV-14 says the model always has a way to write a change request and a decision record about its items. The search may add fields, links and rules to them, and restructure them, but it may not remove either one. Removing one is an invariant change, so it's declined in a run and starts a new run if the owner approves it.

3. **They're exempt from the departure count, like the envelope.** They cite no anchor item and cost no departure energy. Anything the search adds to them still cites an anchor item or counts as a departure. A change request's routing can cite RACI items where the search links them.

4. **Their starting shape is as follows (approved by the owner on 2026-12-16).** References to other items are plain id strings, because reference syntax is left to the search (ADR-001 point 7). The search may change how they're written.

   **ChangeRequest**
   - `id`
   - `title`
   - `description`: what should change, and why
   - `touches`: the items the change would affect
   - `proposedBy`: who asked for it
   - `status`: `proposed`, `approved`, `rejected`, `withdrawn` or `done`
   - `decision`: the decision record that settled it, if any

   **DecisionRecord**, after Michael Nygard's decision record format
   - `id`
   - `title`
   - `status`: `proposed`, `accepted`, `rejected`, `deprecated` or `superseded`
   - `date`
   - `context`: the forces at play
   - `decision`: what was decided
   - `consequences`: what follows from it
   - `about`: the items the decision concerns
   - `supersedes`: earlier decision records it replaces

## Options considered

- **Leave them to the search.** It tests whether the probes earn them, but the owner wants them whatever the probes show. They'd enter as departures at 50 energy each, and the search could drop them later.
- **Add a decision-record anchor**, such as Nygard's format or MADR. That covers decision records but not change requests, and it adds a twelfth anchor reading to pin and sign off. It still wouldn't stop the search from removing them.
- **Seed them but let the search move them freely.** Simpler, but if the benchmark never exercises them, the search would remove them as `excess` findings.
- **Freeze them as written.** It protects them, but it stops the search from linking them into the rest of the model as it grows.

## Consequences

- The anchor readings aren't part of S0. ADR-001 point 1 lists them in it, but they're inputs pinned by hash beside S0: no move can change them, and they reach the search only through bundles, persona grounding and the departure term in energy. S0 is what the search changes: the envelope, the two seed elements and an empty rule catalog.
- S0 isn't empty any more. ADR-001's reason for not seeding S0, that seeded items enter without the findings that earned them (INV-10), doesn't apply here. These two are required by an invariant, not proposed as concepts the search should find.
- Reviewers can file findings against the two elements like any other, except a proposal to remove one, which triage declines as an invariant change.
- Examples may use them. A probe's document can carry change requests and decision records where its sources show them.
- The routing exercise could later write its change requests as ChangeRequest items in the probe's document. That's a separate decision.
