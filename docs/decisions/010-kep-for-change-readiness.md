# ADR-010: Add the KEP process as a fourteenth anchor, read by change-steward, for readiness, impact and relations between changes

- **Status:** accepted (2026-12-19, owner)
- **Date:** 2026-12-19
- **Tracking:** `is-7zz.29.1`
- **Amends:** [ADR-005](005-change-and-decision-anchors.md) point 2 (fourteen anchors, not thirteen) and its rejection of KEPs under Options considered. ADR-008's fixed panel of fourteen personas is unchanged.

## Context

change-steward reviews the model against PEP 1 and MADR. Between them, they cover how a change to a product's intent is proposed, reviewed and decided, and how the decision is recorded. The owner wants more from a proposal before it's approved for implementation:

- a design and a plan;
- links to the parts of the product's intent it creates, reads, updates or deletes;
- a status, which gives context for everything else;
- relations to the other proposals in flight, so that overlap and duplicated work show up before the work is done.

PEP 1 has none of these, apart from `Requires` and `Replaces`. Its Accepted status means approved, not ready to build. It names no design section apart from the specification and no test plan, and it has no readiness review.

ADR-005 passed KEPs over because they "lean toward implementation (graduation criteria, feature gates)". That's true of half the template. The other half is what's missing here: KEP-0000 makes design details, a test plan and a production readiness review conditions for the `implementable` status, every approver must approve that move, and `see-also` and `replaces`/`superseded-by` link proposals. The parts ADR-005 objected to can be left out of the reading, the way PEP 1's reading leaves out Python's venues and numbering.

## Decision

1. **The KEP process becomes a fourteenth anchor** (`experiment/materials/anchors/kep.md`, prefix `KEP`): KEP-0000, the KEP template and `kep.yaml`, pinned by commit of `kubernetes/enhancements`. It's Apache-2.0, so the reading quotes. Its Scope leaves out release milestones, maturity stages, graduation criteria, feature gates and conformance, the readiness questionnaire's answers (they belong to operations), Kubernetes' venues and tooling, and numbering mechanics.

2. **change-steward reads it.** There's no new persona, and the panel stays at fourteen (ADR-008 point 7). change-steward's skill adds four checks:
   - **Ready to implement:** design apart from proposal, goals with how success will be known, non-goals, risks and who reviews them, a test plan, a migration path, and a readiness review before approval.
   - **What it touches:** links from a proposal to the intent it adds, changes, removes or relies on.
   - **Status as context:** KEP's statuses map onto PEP 1's.
   - **Relations between changes:** requires, related, replaces, and the overlap or duplication a write-up's sources show, each read with both proposals' statuses.

3. **Expressiveness, not a gate.** The model must be able to say these things where a product's sources hold them. It doesn't have to require them of every product. Most products have no readiness gate, and change-steward must not ask a write-up to invent one.

4. **Relations only, no schedule.** The model states how changes relate. It doesn't schedule them, target milestones, or track how far implementation has got: those are project state.

5. **The impact set points at a product's intent**, not at the model's own constructs, and not at groups. KEP names affected groups (participating SIGs); the owner wants the specific intent. Neither anchor has an item for that, so findings about it rest on write-up evidence, citing the nearest KEP items or none.

## Options considered

- **A separate persona for implementation planning.** It would make the panel fifteen, which breaks ADR-008's fixed panel and shifts the energy scale. It would also overlap change-steward on every proposal, as ADR-005 found for one persona per anchor.
- **Widen change-steward without a new anchor.** The checks would have nothing to cite, and the criteria would be a guess, which ADR-005 rejected for the seeds.
- **Rust RFCs.** KEP-0000 says KEP was "essentially stolen from the Rust RFC process". The Rust process has no metadata schema, no `implementable` status and no readiness review, so it adds less than KEP over PEP 1.
- **Configuration-management standards** (IEEE 828, ISO 10007, MIL-HDBK-61A, the NASA SE Handbook). They cover impact analysis and change boards, but the first two are paywalled, and all four are about configuration items of a built system, which is close to INV-1's runtime line.
- **A gate on proposals.** It would make the model enforce readiness on every product. That's process, not intent, and products without a gate would be forced to invent one.

## Consequences

- **Fourteen anchor readings.** INV-9, the anchors README, `experiment/experiment.md` and the experiment protocol say fourteen. The Anchors condition gets fourteen write-ups per product, and `power.py`'s preparation-call count changes to match.
- **change-steward's bundle grows by one reading.** That makes its reviews cost more per measurement, but nobody is added to the panel.
- **More overlap for the search to unify.** KEP overlaps PEP 1 almost everywhere: statuses, approvers, editor, replacement, alternatives. It also overlaps RACI through its DACI roles and MADR through confirmation. change-steward files `bad` when the model defines any of these twice (INV-12).
- **Relations between changes have thin anchors.** Only "requires", "related" and "replaces" are items. Overlap, conflict and duplication enter only where write-ups need them, as any concept without an item does.
- **Done before any run.** No build run has started, so the change doesn't restart anything.
