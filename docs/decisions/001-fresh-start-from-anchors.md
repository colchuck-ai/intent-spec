# ADR-001: Start the experiment over from an empty model and eleven pinned anchors

- **Status:** accepted
- **Date:** 2026-12-16
- **Tracking:** beads epic `is-7zz` (this record is `is-7zz.1`)
- **Amended by:** [ADR-002](002-run-state-in-git.md) (point 9: run state lives in git, not beads); [ADR-004](004-seed-change-requests-and-decision-records.md) (point 1: S0 holds two seed elements, and the anchor readings are inputs beside it, not part of it); [ADR-005](005-change-and-decision-anchors.md) (point 1: S0 is the envelope and an empty rule catalog again, with no seed elements; point 2: two more anchors, PEP 1 and MADR, for thirteen); [ADR-011](011-empty-s0.md) (point 1: S0 is an empty schema and an empty rule catalog, with no envelope)
- **Supersedes:** the v1 decision records (`ADRs/001-schema-and-rego-rules.md`, `ADRs/002-prose-rules-and-resolution.md`), kept under the tag `archive/erd-model`. Decision record numbers restart at 001 for v2.

## Context

The first experiment annealed an ERD-based model (`erd.md`, Cypher rules on Neo4j, eight examples) over two rounds. Two problems came out of it.

The model was fitted to its own examples. Every round drew findings from the same eight products, so a change that helped them was kept whether or not it would hold up on a product nobody had modelled yet. Nothing in the process measured that.

The anchors were never pinned. INV-9 said the established models settle questions of principle, but no reading of JTBD, C4, DFD3 or HCGF was ever written down with a version and numbered elements. A reviewer arguing from "what C4 says" was arguing from memory, so a departure from an anchor couldn't be told apart from a misreading of it.

A fresh clone then showed that the beads behind rounds 1 and 2 had never been pushed to the remote. The findings, moves and 21 deferred decisions survive only as closure events in `.beads/interactions.jsonl`. Rebuilding that history would mean reconstructing decisions from their outcomes, so we're starting over instead.

## Decision

1. **The search starts from an empty model.** S0 is the document envelope (`id`, `version`, `intentSpec`, `imports`) plus the pinned anchor readings as text. Nothing from `erd.md` is carried over, so every element in the model has to be added by a move that a finding on an example justifies (INV-10).

2. **Eleven anchors, each pinned to a version and answering one question about intent.** Each gets a reading in `anchors/` with a numbered list of its elements, relationships and rules (`is-7zz.3`), so schema elements can cite an anchor item and anything that can't is a recorded departure.

   | Area | Anchor | Question it answers |
   |---|---|---|
   | Product | Ulwick's Outcome-Driven Innovation (JTBD) | What job is the product hired for, and which outcomes define doing it well? |
   | Engineering | C4 | What is the software made of, and how do its parts relate? |
   | Engineering | DFD3 | Where does data flow, and which trust boundaries does it cross? |
   | Security | STRIDE (with Shostack's Four Question Framework) | What can go wrong? |
   | Security | NIST SP 800-30 Rev. 1 | How likely and how harmful is each risk? |
   | Privacy | LINDDUN | What can go wrong for the people whose data it handles? |
   | GRC | ComplianceForge HCGF | Which controls govern the product, and why? |
   | GRC | NIST OSCAL | How are controls, components and responsibilities written down for machines? |
   | Operations | OpenSLO | What reliability does the product promise? |
   | Operations | NIST SP 800-34 Rev. 1 | How does it keep running, or recover, after a disruption? |
   | Accountability | RACI (OSCAL role, party and responsible-party as its machine-readable form) | Who is responsible and accountable for each piece of intent? |

   Anchor versions default to the latest stable release.

3. **Six goals.** The model should be:
   - **simple**
   - **complete**
   - **accurate** (faithful to its anchors)
   - **composable**
   - **agent-friendly**
   - **accountable**: every piece of intent has an accountable owner, and a change request routes to the A and C of every item it affects, across imports. A routing exercise each round checks this, so the ripple effect of a change is tested on real examples instead of assumed.

4. **Responsibility is in the model; permissions are not.** RACI assignments are part of intent, because who must review a change is a question about the product. Permission tiers (owner, editor, reader) belong to whatever platform hosts the documents, and can be generated from RACI, so the model doesn't take on access control.

5. **The deliverable keeps the form from v1 ADR-002.** The spec is three parts versioned together by directory: a JSON Schema for syntax, a rule catalog for semantics, and a conformance suite whose invalid cases each name the rule ID or schema path they break. Resolution (imports, references, cycles, defaults) is its own chapter and phase, and semantic rules are stated against the resolved document only. That split held up in the v1 Rego spike, where rules written against unresolved documents silently lost transitive imports.

6. **Rules run in an unshipped Python reference checker.** No Neo4j and no Cypher. Implementations of intent-spec are programs, so rules written in Python don't need translating out of a graph query language. The checker lives in this repository, has one function per rule named after its ID, and is never released. `make test` runs it against the whole suite, so a model change is one commit: catalog, schema, cases and checker together.

7. **Reference syntax, id scope and identity are left to the search.** Typed references, qualified ids such as `jobs.x`, and how items keep their identity across versions are design questions the annealing can answer from evidence, so we don't decide them by hand. The checker keeps reference parsing in one place, so a move that changes the syntax touches one function and one schema definition.

8. **Invariants.** Five stay fixed, listed in [`docs/invariants.md`](../invariants.md):
   - INV-1 (intent only), INV-9 (anchors), INV-10 (every change earns its place) and INV-12 (each concept exists once) define the experiment.
   - INV-2 (two layers of checks) defines the deliverable's form.

   INV-3 (flat maps, stable pointers), INV-7 (one way to refer to anything) and INV-13 (stable identity) are released to the search, since they decided by hand the questions in point 7.

9. **How the experiment runs.** These were decided alongside the restart and are written up in the protocol (`is-7zz.5`):
   - Findings are rated Reject, Blocker, Major or Minor, replacing P1 to P3, with proposed weights of 30, 10, 3 and 1.
   - Every reviewer persona and role is a versioned skill.
   - A script (`anneal`, in `experiment/anneal/`) orchestrates the run, not an agent session. Each agent runs in a nono sandbox with network access only to the model API and read access only to its context bundle, and emits JSON. The script owns beads, git and run records, so a round can be audited and replayed.
   - Agent models, tool versions and the harness commit are pinned per run and recorded per round.
   - The search runs as K independent replicates (K=3 to start) that differ only in seed, compared on a held-out test set that no run ever sees as a probe (`is-7zz.14`, `is-7zz.15`).

## Options considered

- **Continue from the round 2 model.** It keeps two rounds of work, but the work was fitted to eight examples against unpinned anchors, and its deferred decisions are lost. Every element would carry a justification we can no longer check.
- **Restart, but seed S0 with the old entities.** It saves early rounds, but those entities would enter without the findings that earned them, which breaks INV-10 from the first round.
- **Keep the old four anchors (JTBD, C4, DFD3, HCGF).** They left privacy, risk assessment, reliability, continuity and ownership without a source, so reviewers in those areas argued from their own judgment. The seven added anchors give each of those a pinned reading.
- **Keep INV-3, INV-7 and INV-13 fixed.** They're reasonable defaults, but they were chosen by hand before any example tested them, and the restart exists to let examples decide.

## Consequences

- Early rounds will be slow and the model small. Moves per round are capped and there's no genesis batch, so the first elements are each traceable to one finding.
- The anchor readings become the definition of a departure. Paraphrase-only sources (ODI, HCGF, the LINDDUN trees, the STRIDE book) are our reading of the source and need a human to sign off each one before round 1.
- The v1 history stays in git under `archive/erd-model` and in `docs/journal.md`, so the reasoning behind v1 decisions is still there to compare against what v2 finds.
- Beads have to be pushed to the remote (`bd dolt push`) as part of every session, so the evidence behind each move can't be lost again.
