# ADR-005: Anchor change records and decision records, and review them with a core persona, instead of seeding them

- **Status:** accepted; superseded by [ADR-008](008-plain-threshold-annealing.md)
- **Date:** 2026-12-17
- **Tracking:** `is-7zz.22`
- **Supersedes:** [ADR-004](004-seed-change-requests-and-decision-records.md), except its first consequence (the anchor readings are inputs beside S0, not part of it), which stands
- **Amended by:** [ADR-010](010-kep-for-change-readiness.md) (point 2: a fourteenth anchor, the KEP process, read by change-steward; and its rejection of KEPs)
- **Amends:** [ADR-001](001-fresh-start-from-anchors.md) point 1 (S0 has nothing in it but the envelope again) and point 2 (thirteen anchors, not eleven)

## Context

ADR-004 seeded S0 with two elements, ChangeRequest and DecisionRecord, because the owner wants every product's document to be able to propose a change to its intent and record the critical decisions about it, whatever the probes show. It protected them with a new invariant, INV-14, and exempted them from the departure count.

That made the seeds the one place the protocol doesn't trust its own method. Everything else in the model is added by a move that a finding on an example justifies (INV-10), and traces back to an anchor (INV-9). The seeds were added by hand, and the protocol paid for them with special cases: in the departure term, the counting rules, anchor fidelity, the glossary, and a new invariant whose only job was to protect them. ADR-004 got around INV-10 by saying the seeds were required by an invariant, but that invariant was written to protect the seeds, so the argument is circular. Their fields were a guess made before any example tested them.

ADR-004 rejected leaving them to the search because they'd enter only "if a probe happened to need them," as departures, and the search could remove them as `excess`. Every other area of the model avoids both problems the same way: an anchor gives it something to cite, and a persona grounded in that anchor asks for it every round. Change and decision records had neither. Documenting critical decisions, and proposing and incorporating changes, is a discipline of its own with established models, so it gets the same treatment as product, security or operations.

## Decision

1. **S0 is the document envelope and an empty rule catalog.** No seed elements.

2. **Two new anchors, bringing the total to thirteen.** Both are open and can be quoted, so neither reading needs a paraphrase sign-off.

   | Area | Anchor | Question it answers |
   |---|---|---|
   | Change | PEP 1, *PEP Purpose and Guidelines* (prefix `PEP`), pinned by commit of `python/peps` | How is a change to the product's intent proposed, reviewed, decided and taken in? |
   | Decisions | MADR 4.0.0, Markdown Any Decision Records (prefix `MADR`) | Which decisions shaped the product, what was weighed, and why was this chosen? |

   PEP 1 is public domain or CC0-1.0. It covers a proposal's lifecycle (Draft, Accepted, Provisional, Deferred, Rejected, Withdrawn, Final, Superseded), who decides (a delegate appointed by the deciding body), and how proposals require, replace and supersede each other. It's about changing what something is meant to be, not what it does at runtime, so it sits inside INV-1. MADR is MIT or CC0-1.0. It records a decision's status, date, decision-makers, consulted and informed, its drivers, the options considered, the outcome, its consequences and how it will be confirmed. Its consulted and informed fields are RACI's C and I, which gives the search an obvious unification to find (INV-12).

3. **A ninth core persona, change-steward, reviews against both.** It joins the core panel, so every round has twelve reviewers (nine core, three specialists). It covers the new areas, change and decisions, the way governance covers GRC and accountability. Its skill names the PEP and MADR items it reviews against. Its lens is that of someone who has to propose a change to the product's intent, see it through review and record the decision that settles it.

4. **The routing exercise asks for the change and the decision to be written down.** For its test change, each reviewer checks three things: whether the document can state the change as a proposal linked to the items it touches; whether it identifies the RACI roles for those items, across imports (as before); and whether it can record the decision that settles the change, linked to the same items. Anything the document can't say is a finding with goal `accountable`. The test change is the evidence, so triage counts these findings as needed by the probe's example (INV-10). Change-steward judges what a complete proposal and decision need, from its anchors. The other reviewers check that the routing reaches their own areas.

5. **INV-14 is retired.** No invariant protects these elements. They're kept the way every other concept is: an anchor they cite and a core persona who'd file gaps the round they disappeared.

6. **No special cases in energy.** Elements the search adds for changes and decisions cite PEP, MADR or RACI items like any other element, or they're departures.

## Options considered

- **Keep the seeds (ADR-004).** It guarantees the elements exist and keeps the shape the owner approved. It costs an invariant, the special cases above, and an exception to INV-10.
- **No new anchors, only the routing exercise.** Every reviewer would ask for proposals and decisions, with the governance persona's skill holding ADR-004's field lists as review criteria. It adds no anchor readings, but the elements would enter as departures at 50 each, and the routing findings of the first few rounds might not outweigh that. The criteria would also come from a guess, not an established model.
- **Nygard's 2011 post for decision records.** It's the original form, and ADR-004's fields followed it, but it has no version and no license to quote, and it has no deciders, options or confirmation. MADR grew out of it.
- **Kubernetes KEPs or NIST SP 800-128 for change.** KEPs lean toward implementation (graduation criteria, feature gates). SP 800-128 governs changes to deployed configuration, which is close to INV-1's runtime line. PEP 1 is about changing what something is meant to be.
- **Change-steward as a specialist.** It's cheaper, but it would review in only about every other round. As a core persona it reviews every round's routing exercise.
- **Two personas, one per anchor.** Every test change touches both a proposal and a decision, so the two would overlap on every finding.

## Consequences

- **No guarantee, but the same footing as everything else.** With ADR-004 the elements existed whatever the probes showed. Now they exist because a core persona and the routing exercise ask for them every round, and they cite anchors when they enter. Whether they appear, when, and in what shape is a result the run's events show.
- **Their shape is the search's.** The ADR-004 field lists are dropped. The model may write proposals and decisions however the search finds best, and may merge them with anchored concepts such as RACI assignments or OSCAL's responsible parties.
- **Thirteen anchor readings.** `anchors/` gets `pep1.md` and `madr.md`, written to the readings' format and pinned like the others. The task evals' second baseline is the thirteen readings side by side. INV-9 and the README say thirteen.
- **The panel costs more.** One more reviewer per round, every round, and one more persona at Evaluate (fourteen). The routing exercise's three checks cost nothing extra: they're in each reviewer's single step.
- **"Change request" is no longer a reserved term in the protocol.** The routing exercise's hypothetical change is still called a test change, so it isn't confused with whatever the model ends up calling a proposal.
- **Probes can carry them.** Where a probe's own repository keeps decision records or change proposals (many keep ADRs or RFCs), the author models them like any other intent.
