# MADR

- **Source:** MADR, Markdown Architectural Decision Records, https://github.com/adr/madr. Primary: `template/adr-template.md` (the full template) and `template/adr-template-minimal.md` (the mandatory sections). Supporting, at the same tag: `docs/index.md` (the project's own description), `README.md`, `CHANGELOG.md`, and MADR's own decision records `docs/decisions/0008-add-status-field.md`, `0009-support-links-between-adrs-inside-an-adrs.md`, `0013-use-yaml-front-matter-for-meta-data.md`, `0014-allow-neutral-arguments.md`, `0015-include-consulting-informed-of-raci.md` and `0018-use-confirmation-as-heading.md`, which explain why the template has the fields it has.
- **Pin:** tag `4.0.0` (annotated tag object `61cc5891d9e160c0db8b18d5fd45f9123a7a1c21`), commit `2475fe1973f66a12aaf58a91d8fa7b42c0f5ea3d` (committed 2024-09-17T10:59:52Z). sha256: `template/adr-template.md` `4903614bbae9aeb2aa811caeb9e156677ef1a993872af6ff8dcfb67b2266cae1`; `template/adr-template-minimal.md` `1ba5eb74f5925442b04dd9c2418ce332f923be8aeadc83e3c081f54f9c9ec28f`; `docs/index.md` `78238fd426d913d1b59b34750e206d39f984e045c9f04658793af29661288e3f`; `docs/decisions/0008-…` `049fed1e4ab7cd3883d23de65dee174af6f700070d2eca7707705ac62c4bd88b`; `0009-…` `a006a4bc2dec7280d286085d7879155a9d20c3c7806649cb85cc340931afcd26`; `0013-…` `cded9e989b05450becef142eb6ad10040b54d18334726239f18fe8c0b1945bac`; `0014-…` `b49906be9c0cbe9424027cff0184955d84ee85e6bb1f4318fad47f4c452c1c50`; `0015-…` `6ef6653da7a49409691a87921cf523894a2c9916088b806d7a6c796bb1bdc202`; `0018-…` `1a91aac93fd5afd1cb6e63fefbc0057660561926c2be6d732cb886e76b3573af`.
- **License:** MIT OR CC0-1.0 (`LICENSE`; README § License: "You can choose between one of them if you use this work.").
- **Use:** quote
- **Retrieved:** 2026-12-17
- **Bead:** is-7zz.23

Citation forms: `[T § X]` names a heading or front-matter field in `template/adr-template.md`; `[Tmin]` is `template/adr-template-minimal.md`; `[idx § X]` names a heading in `docs/index.md`; `[ADR-00NN]` is MADR's own decision record of that number; `[CL 4.0.0-beta]` is that release's entry in `CHANGELOG.md`. All at the pinned commit.

## Scope

MADR answers: which decisions shaped the product, what was weighed, and why was this chosen? It is a Markdown template for one decision record: the problem, the forces on it, the options considered with their pros and cons, the option chosen and why, its consequences and how it will be confirmed, plus metadata on status, date and the people involved. MADR records decisions about what a product is meant to be, which sits inside INV-1; its Confirmation section describes how conformance will be checked, which is intent about a check, not its result.

**What intent-spec takes:**

- The decision record (E1) and its sections (E7–E15).
- Its metadata: status (E2), date (E3), decision-makers (E4), consulted (E5) and informed (E6).
- The structure of the reasoning: drivers, options, the chosen option and its justification, consequences, and good, neutral and bad arguments (R1–R8).
- Which sections are mandatory and which optional (C1–C3), and the rules MADR's own records add about status, links and arguments.

**What we leave out:**

- **File and folder conventions.** `docs/decisions/`, the `NNNN-title-with-dashes.md` file name, category subfolders, Jekyll front matter (`parent`, `nav_order`), markdownlint and the npm package. They're how a repository stores records, not what a record says. Where a convention carries meaning (a record has an identifier other records can cite) it's kept in R10 and the reading notes.
- **The bare templates.** `adr-template-bare.md` and `adr-template-bare-minimal.md` have the same sections as the full and minimal templates without explanations, so they add no items.
- **Template prose that is only advice on writing** (two to three sentences, illustrative stories, links to collaboration boards).
- **Whether a confirmation passed.** Confirmation (E12) says how compliance will be checked. The outcome of running that check is observation, so it's out under INV-1.

## Elements

- **MADR-E1. Decision record (ADR).** A record that "details a single AD and its underlying rationale", where an architectural decision is "a justified software design choice that addresses a functional or non-functional requirement of architectural significance". MADR is "a streamlined template for recording architectural significant decisions in a structured manner", but "we offer the MADR template to capture any decision." [idx (lead); idx § Overview]
- **MADR-E2. Status.** Optional metadata giving the record's state: `"{proposed | rejected | accepted | deprecated | … | superseded by ADR-0123"`. [T front matter `status`; ADR-0008]
- **MADR-E3. Date.** Optional metadata: `{YYYY-MM-DD when the decision was last updated}`. [T front matter `date`]
- **MADR-E4. Decision-makers.** Optional metadata: `{list everyone involved in the decision}`. Called "Deciders" before 4.0.0. [T front matter `decision-makers`; CL 4.0.0-beta § Changed]
- **MADR-E5. Consulted.** Optional metadata: `{list everyone whose opinions are sought (typically subject-matter experts); and with whom there is a two-way communication}`. Taken from RACI. [T front matter `consulted`; ADR-0015]
- **MADR-E6. Informed.** Optional metadata: `{list everyone who is kept up-to-date on progress; and with whom there is a one-way communication}`. Taken from RACI. [T front matter `informed`; ADR-0015]
- **MADR-E7. Title.** `{short title, representative of solved problem and found solution}`. [T § (title); Tmin]
- **MADR-E8. Context and Problem Statement.** The context and problem, "e.g., in free form using two to three sentences or in the form of an illustrative story"; it may be put "in form of a question". [T § Context and Problem Statement; Tmin]
- **MADR-E9. Decision Driver.** An optional list item: `{decision driver 1, e.g., a force, facing concern, …}`. [T § Decision Drivers]
- **MADR-E10. Considered Option.** A list item naming one option by title. [T § Considered Options; Tmin]
- **MADR-E11. Decision Outcome.** The chosen option and its justification: `Chosen option: "{title of option 1}", because {justification. e.g., only option, which meets k.o. criterion decision driver | which resolves force {force} | … | comes out best (see below)}.` [T § Decision Outcome; Tmin]
- **MADR-E12. Consequence.** An optional list item under the outcome: "Good, because {positive consequence...}" or "Bad, because {negative consequence...}". [T § Decision Outcome > Consequences; Tmin]
- **MADR-E13. Confirmation.** An optional subsection describing "how the implementation of/compliance with the ADR can/will be confirmed", e.g. "a design/code review or a test". The template notes it is "included in many ADRs". [T § Decision Outcome > Confirmation; ADR-0018]
- **MADR-E14. Pros and Cons of an Option.** An optional section per option, with an optional description (`{example | description | pointer to more information | …}`) and a list of arguments. [T § Pros and Cons of the Options]
- **MADR-E15. Argument.** One item in an option's pros and cons: "Good, because {argument a}", "Neutral, because {argument c}" or "Bad, because {argument d}". "Neutral" is for an argument that "weights neither for good nor bad". [T § Pros and Cons of the Options; ADR-0014]
- **MADR-E16. More Information.** An optional section for "additional evidence/confidence for the decision outcome", "the team agreement on the decision", "when/how this decision ... should be realized and if/when it should be re-visited", and links "to other decisions and resources". [T § More Information; ADR-0009]

## Relationships

- **MADR-R1. A record addresses one decision.** An ADR "details a single AD". [idx (lead)]
- **MADR-R2. A record weighs two or more options; "numbers of options can vary".** The template lists three, with a comment that the number varies; the minimal template keeps the list. [T § Considered Options; Tmin]
- **MADR-R3. The outcome chooses exactly one considered option, by title.** "Chosen option: "{title of option 1}"". [T § Decision Outcome]
- **MADR-R4. The justification refers to drivers or to the pros and cons.** Its example forms are meeting "k.o. criterion decision driver", resolving a "force", or "comes out best (see below)", pointing to the Pros and Cons section. [T § Decision Outcome]
- **MADR-R5. Each option's pros and cons are filed under that option's title.** One `### {title of option}` subsection per option. [T § Pros and Cons of the Options]
- **MADR-R6. Arguments can refer to drivers.** MADR's examples phrase arguments as "it addresses decision driver 2" or "it does not address decision driver 3". [ADR-0014]
- **MADR-R7. Consequences belong to the outcome.** Consequences and Confirmation are subsections of Decision Outcome, about the chosen option. [T § Decision Outcome; CL 4.0.0-beta § Changed]
- **MADR-R8. A record can be superseded by another record.** The status `superseded by ADR-0123` names the record that replaces it. [T front matter `status`; CL 4.0.0-beta § Removed]
- **MADR-R9. A record can link to other records.** Links go in More Information, e.g. for "a follow-up to another decision". [ADR-0009; T § More Information]
- **MADR-R10. Records are identified for reference.** A record is referred to by an identifier ("ADR-0123"); in MADR's own repository it is a consecutive four-digit number. [T front matter `status`; idx § Applying MADR to your project > Create a new ADR]
- **MADR-R11. People attach to a record in three roles.** Decision-makers, consulted and informed each list zero or more people. [T front matter]

## Constraints

- **MADR-C1. Mandatory sections.** Title, Context and Problem Statement, Considered Options and Decision Outcome are the only sections the full template doesn't mark optional, and the minimal template "only contains mandatory sections". [Tmin; T; README § Quick start]
- **MADR-C2. Optional sections.** Decision Drivers, Consequences, Confirmation, Pros and Cons of the Options, More Information and each option's description are marked "This is an optional element. Feel free to remove." [T]
- **MADR-C3. All metadata is optional.** "These are optional metadata elements. Feel free to remove any of them." [T front matter]
- **MADR-C4. The outcome gives a reason.** The chosen option is always followed by "because" and a justification. [T § Decision Outcome; Tmin]
- **MADR-C5. Consequences and arguments use the same grammar.** Both are "Good, because ..." / "Bad, because ..." items (arguments may also be "Neutral, because ..."). [T; ADR-0014]
- **MADR-C6. The status value is a string, with a link-free identifier for supersession.** `status:` is quoted "to tell YAML it's a string", and the superseding record is given by identifier only: "Only identifier should be put." [CL 4.0.0-beta § Changed, § Removed]
- **MADR-C7. Status values are open-ended.** The template lists `proposed`, `rejected`, `accepted`, `deprecated` and `superseded by ...`, with "…" allowing others. [T front matter `status`]
- **MADR-C8. The date is the last update.** `date` holds "when the decision was last updated", in `YYYY-MM-DD`. [T front matter `date`]
- **MADR-C9. Only C and I are taken from RACI.** MADR rejected adding all four RACI roles because people "get confused about who is "accountable" and who is "responsible"", and because "if decisions are mostly taken by consensus in small committees, then there might not be an "accountable" person." [ADR-0015]
- **MADR-C10. Consulted is two-way, informed is one-way.** [T front matter `consulted`, `informed`]
- **MADR-C11. Confirmation is meant to allow informal checks.** "Validation" was rejected as out of scope and "verification" as "often bound to a formal tool or formal procedure"; "We wanted to enable also less formal checks." [ADR-0018]
- **MADR-C12. Any decision may be recorded.** "Do not take the term "architecture" too seriously"; "any (important) decision should be captured in a structured way". [idx § Overview]

## Reading notes

- **The name.** MADR 3.0.0 renamed the template "Markdown Any Decision Records"; 4.0.0 renamed it back to "Markdown Architectural Decision Records" [CL 4.0.0-beta § Changed], while saying it can still record any decision (C12). [ADR-005](../../../docs/decisions/005-change-and-decision-anchors.md) uses the 3.x name. The pinned version is 4.0.0, so this reading uses the 4.0.0 name.
- **No required people.** Decision-makers, consulted and informed are all optional (C3), and MADR deliberately has no accountable role (C9). RACI-C1 (exactly one Accountable) and MADR-C9 pull in different directions; how a model that has both handles a decision taken by consensus is for the search.
- **Status has no lifecycle.** MADR lists status values but no transitions, no rule about who sets a status, and no required status. PEP 1 has all three (PEP-E11, PEP-R12, PEP-R13). The status values overlap in part: both have `accepted`, `rejected` and `superseded`, and MADR's `proposed` is close to PEP 1's Draft.
- **"numbers of options can vary"** The template doesn't say a record needs more than one option. Its outcome form "only option, which meets k.o. criterion" suggests a record with one viable option is allowed. We read R2 as usual, not required.
- **The minimal template keeps Consequences.** `adr-template-minimal.md` contains Consequences though it is marked optional, which README's comment acknowledges. We read Consequences as optional (C2).
- **Deprecated.** `deprecated` appears as a status with no definition. Read in its ordinary sense: the decision no longer holds, with no replacing record.
- **MADR's own records are background.** ADR-0008 to ADR-0018 explain the template; their own options, pros and cons are not items. Only their outcomes are cited, where they settle what a template field means.
- **Overlap with other anchors.** Consulted and informed (E5, E6) are RACI's C and I (RACI-E8, RACI-E9) by MADR's own account (ADR-0015); decision-makers are close to RACI's A or R but MADR declines to say which. Considered options, pros and cons and the outcome cover the same ground as PEP 1's Rationale and Rejected Ideas (PEP-E27, PEP-E29) and its Resolution (PEP-E23); MADR's `superseded by` matches PEP 1's Superseded-By and Replaces (PEP-R10). The model must not define these twice (INV-12); how they unify is left to the search.
