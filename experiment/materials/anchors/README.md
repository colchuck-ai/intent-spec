# Anchors

Each file here is our pinned reading of one established model: what it says, at a fixed version, broken into numbered items that reviewers and the model can cite. The readings are what INV-9 and INV-10 measure against. Each reviewer persona carries the readings of the anchors it speaks for, and files findings when the model can't express them or bends them out of shape, so the readings decide what counts as contradicting or bending an anchor ([ADR-001](../../../docs/decisions/001-fresh-start-from-anchors.md), [ADR-008](../../../docs/decisions/008-plain-threshold-annealing.md)).

| File | Anchor | Question it answers |
|---|---|---|
| [odi.md](odi.md) | Ulwick's Outcome-Driven Innovation (JTBD) | What job is the product hired for, and which outcomes define doing it well? |
| [c4.md](c4.md) | C4 | What is the software made of, and how do its parts relate? |
| [dfd3.md](dfd3.md) | DFD3 | Where does data flow, and which trust boundaries does it cross? |
| [stride.md](stride.md) | STRIDE, with the Four Question Framework | What can go wrong? |
| [sp800-30.md](sp800-30.md) | NIST SP 800-30 Rev. 1 | How likely and how harmful is each risk? |
| [linddun.md](linddun.md) | LINDDUN | What can go wrong for the people whose data it handles? |
| [hcgf.md](hcgf.md) | ComplianceForge HCGF | Which controls govern the product, and why? |
| [oscal.md](oscal.md) | NIST OSCAL | How are controls, components and responsibilities written down for machines? |
| [openslo.md](openslo.md) | OpenSLO | What reliability does the product promise? |
| [sp800-34.md](sp800-34.md) | NIST SP 800-34 Rev. 1 | How does it keep running, or recover, after a disruption? |
| [raci.md](raci.md) | RACI | Who is responsible and accountable for each piece of intent? |
| [pep1.md](pep1.md) | PEP 1, *PEP Purpose and Guidelines* | How is a change to the product's intent proposed, reviewed, decided and taken in? |
| [kep.md](kep.md) | The Kubernetes Enhancement Proposal process (KEP-0000 and its template) | Is a change ready to implement, what does it touch, and how does it relate to other changes in flight? |
| [madr.md](madr.md) | MADR 4.0.0 | Which decisions shaped the product, what was weighed, and why was this chosen? |

## Format

Every reading has the same sections, so agents and the static checks can read them all the same way:

1. **Header**: a bullet list with `Source`, `Pin` (version, commit or edition, plus a sha256 for a downloaded file where we have one), `License`, `Use` (`quote` or `paraphrase only`), `Retrieved` (date) and `Bead`.
2. **Scope**: the question the anchor answers for intent-spec, what we take from it, and what we leave out and why (for example, observed values are out under INV-1).
3. **Elements** (`<PREFIX>-E<n>`): the things the model names.
4. **Relationships** (`<PREFIX>-R<n>`): how elements connect, with direction and cardinality where the source gives them.
5. **Constraints** (`<PREFIX>-C<n>`): the rules the source states or clearly implies (a must, a should, a forbidden combination).
6. **Reading notes**: places where the source is ambiguous, silent or inconsistent, and how we read it. A reading note is not an item and can't be cited.

Each item is one bullet: `- **C4-E3. Container.** Definition. [citation]`. The definition is a quote only when `Use` is `quote` (short, attributed); otherwise it's our paraphrase. Every item has a citation to a section, page, heading or URL fragment of the pinned source. A citation we couldn't check against the source itself is marked `[unverified]`, so a human knows where to look before approving.

## Numbering

Numbers are stable. Once a reading is approved, an item keeps its number for the life of the experiment, and a removed item's number is never reused, so a citation in the schema never silently changes meaning. A re-pin to a new version of an anchor is an apparatus change and starts a new run.

## Sources

Source PDFs and books are never committed. Proprietary sources (HCGF, the ODI books, the STRIDE book) are paraphrased with citations, and a human signs off on each of those readings before the first build run.
