# RACI

- **Source:**
  - [PMBOK8] Project Management Institute, *A Guide to the Project Management Body of Knowledge (PMBOK Guide)*, 8th ed., 2025: the responsibility assignment matrix (RAM) and RACI chart under resource management. Not seen for this reading.
  - [S1] Michael L. Smith and James Erwin, *Role & Responsibility Charting (RACI)*, PMI California Inland Empire Chapter, 14 pages (PDF created 2005), fetched from the Internet Archive snapshot of 2022-09-16: `https://web.archive.org/web/20220916080044/https://pmicie.org/index.php?option=com_dropfiles&format=&task=frontfile.download&catid=22&id=85&Itemid=1000000000000`. Public secondary source, cited by [S2].
  - [S2] Wikipedia, "Responsibility assignment matrix", `https://en.wikipedia.org/wiki/Responsibility_assignment_matrix`. Public secondary source.
  - [OSCAL-MD] NIST OSCAL, `src/metaschema/oscal_metadata_metaschema.xml`, `https://github.com/usnistgov/OSCAL/blob/v1.2.3/src/metaschema/oscal_metadata_metaschema.xml`.
  - [OSCAL-CD] NIST OSCAL, `src/metaschema/oscal_component_metaschema.xml`, same tag.
- **Pin:** RACI: PMBOK Guide 8th ed. (PMI, 2025), RAM/RACI under resource management; fallback PMBOK Guide 6th ed., sec. 9.1.2.2, p. 317. Neither edition was seen; every PMBOK citation below is [unverified], and the RACI items rest on [S1] (sha256 `7d8d7b2de460402735f420db65fa63f3b9f96d380893ad8e8312a478c2680b26`) and [S2] (revision 1365668878, 2026-07-23T19:32:24Z). OSCAL: tag `v1.2.3`, commit `e061961c7702afeabffdf5e59894d35e748dade1`; `oscal_metadata_metaschema.xml` sha256 `2e87a638e604f79c7d26a5fbed236f2c1b045a6baf5ac366fdec74e3404b7bb9`; `oscal_component_metaschema.xml` sha256 `c95b28997c986af2228dedc7a50718806a208980e612a995d1098677f8e10daa`.
- **License:** PMBOK Guide: proprietary (PMI). [S1]: copyright of its authors and the PMI chapter, no license stated. [S2]: CC BY-SA 4.0. OSCAL: public domain (NIST work).
- **Use:** paraphrase only (the RACI sources are proprietary or unlicensed; OSCAL items are also paraphrased, with element and flag names given as defined names).
- **Retrieved:** 2026-12-16
- **Bead:** is-7zz.3.11

## Scope

RACI answers: who is responsible and accountable for each piece of intent? A responsibility assignment matrix pairs work items with roles and marks each pair with a participation type. intent-spec takes the matrix's structure (item by role, one code per assignment), the four participation types, and the rules about them: exactly one Accountable and at least one Responsible per item, Consulted before a decision and Informed after it, roles rather than personal names. These carry ADR-001's goal **accountable**: every piece of intent has an accountable owner, and a change request routes to the A and C of every item it affects, across imports.

From OSCAL we take the machine-readable form of the same idea: `role`, `party`, `responsible-party` and `responsible-role`, with their references and uniqueness rules, and the `action` assembly's approval and change-request types as the record of a decision on content.

We leave out:

- **The charting process.** [S1]'s five-step process (pick a process, list activities, hold a meeting, get buy-in), facilitation and group-size advice describe how a team builds a chart, not what a product is meant to be. The rules that process produces are kept as constraints.
- **Role behaviour and performance.** [S1] contrasts what a role is meant to do with what its holder actually does (role conception, expectation and behaviour) and lists symptoms of role confusion. What people actually do is observation, so it's out under INV-1.
- **Permission tiers.** Owner, editor and reader belong to the platform hosting the documents (ADR-001, decision 4). RACI says who must do, approve, advise on or hear about a change; it grants no access.
- **OSCAL party contact details** (address, location, email, telephone, external ids). They identify a party but say nothing about responsibility.
- **RACI variants** (RASCI, DACI, CAIRO and others). Noted below only, since the pinned anchor is RACI.

## Elements

- **RACI-E1. Responsibility assignment matrix (RAM).** A chart that sets out which roles take part in which work items, and how. Also called a linear responsibility chart. [S2 lead and "RACI model"; PMBOK8, resource management [unverified]; PMBOK 6th ed. sec. 9.1.2.2 p. 317 [unverified]]
- **RACI-E2. RACI chart.** A RAM whose cells use the four participation types Responsible, Accountable, Consulted and Informed. [S1 pp. 2, 5; S2 "RACI model"; PMBOK8, resource management [unverified]]
- **RACI-E3. Work item.** A row of the matrix: a task, deliverable, activity or decision whose participation is being assigned. [S1 p. 2 ("Decisions or Actions"), p. 6 step 2; S2 "Charting"]
- **RACI-E4. Role.** A column of the matrix: a functional role or position that takes part in work items. A role can be an individual, a group or a whole department, and can sit outside the organization (a customer or supplier). [S1 p. 2 item 2, p. 6 step 3; S2 "Charting"]
- **RACI-E5. Assignment.** One cell: the participation type a given role has for a given work item. [S1 p. 2 item 3; S2 "RACI model"]
- **RACI-E6. Responsible (R).** The participation type of the role or roles that do the work and carry out the action. [S1 p. 5; S2 "RACI model"]
- **RACI-E7. Accountable (A).** The participation type of the role ultimately answerable for the work item or decision: it approves or rejects the result, holds a veto, and delegates the work to the Responsible. Also called approver or approving authority. [S1 p. 5; S2 "RACI model"]
- **RACI-E8. Consulted (C).** The participation type of roles, often subject-matter experts, whose input is sought before the decision or action. [S1 p. 5; S2 "RACI model"]
- **RACI-E9. Informed (I).** The participation type of roles told about the decision or action after it happens, often only on completion. [S1 p. 5; S2 "RACI model"]
- **RACI-E10. OSCAL role.** A function that a party may be assigned to in a given situation. It has a required human-oriented `id` and `title`, and optional `short-name` and a `description` of the role's purpose and responsibilities. Roles are declared in a document's `metadata`. [OSCAL-MD `define-assembly name="metadata"` > `define-assembly name="role"`]
- **RACI-E11. OSCAL party.** A person or organization that can be associated with roles, identified by a machine-oriented `uuid`. [OSCAL-MD `metadata` > `define-assembly name="party"`]
- **RACI-E12. Party type.** The kind of party: `person` (an individual) or `organization` (a group of one or more persons with a purpose). [OSCAL-MD `party` > `define-flag name="type"`, allowed-values `oscal-metadata-party-type-values`]
- **RACI-E13. Organizational affiliation (`member-of-organization`).** A reference from a party to another party, typically an organization, that it belongs to. [OSCAL-MD `party` > `define-field name="member-of-organization"`]
- **RACI-E14. Responsible party (`responsible-party`).** A statement that one or more parties perform a given role in the context of the containing object. [OSCAL-MD `define-assembly name="responsible-party"`]
- **RACI-E15. Responsible role (`responsible-role`).** A statement that a role is responsible for a function relative to the containing object, optionally naming the parties that perform it. [OSCAL-MD `define-assembly name="responsible-role"`]
- **RACI-E16. Document-level responsibility.** A `responsible-party` placed in a document's `metadata`, covering the production, review, publication and use of that document. OSCAL names five role ids for this: `creator`, `prepared-by`, `prepared-for`, `content-approver` (responsible for all content in the document) and `contact`. [OSCAL-MD `metadata` remarks; allowed-values `oscal-metadata-responsible-party-role-ids`]
- **RACI-E17. Action.** A record of something a role within a party did to the content, with a `uuid`, an optional date, a `type` and a type `system`. OSCAL's own types are `approval` and `request-changes`. [OSCAL-MD `define-assembly name="action"`, allowed-values `oscal-metadata-action-type-values`]

## Relationships

- **RACI-R1. Matrix arranges work items by roles.** A RAM has work items on one axis (rows) and roles on the other (columns); each item can involve many roles and each role many items. [S1 p. 2; S2 "Charting"]
- **RACI-R2. Assignment joins one role to one work item.** Each cell carries the participation of exactly that role in exactly that item; an empty cell means the role takes no part. [S1 pp. 8-10 example charts; S2 "Charting"]
- **RACI-R3. Accountable delegates to Responsible.** The A hands the work to the R roles and decides how much of it each R carries. [S1 p. 5; S2 "RACI model"]
- **RACI-R4. Accountable approves Responsible's output.** The A signs off on, or rejects, what the R roles produce. [S1 p. 5; S2 "RACI model"]
- **RACI-R5. Consulted informs the decision before it is made.** Communication between C and the work is two-way and happens before the final decision or action. [S1 p. 5; S2 "RACI model"]
- **RACI-R6. Informed hears after the decision.** Communication to I is one-way and follows the decision or action; an I role may have to act on the outcome. [S1 p. 5; S2 "RACI model"]
- **RACI-R7. Role is filled by people, not identified with them.** The chart names roles so it stays valid when different people fill them. [S1 pp. 6-7 step 3]
- **RACI-R8. responsible-party references one role and one or more parties.** `role-id` points to a role declared in metadata; `party-uuid` (1 or more) points to parties. [OSCAL-MD `responsible-party`: flag `role-id`, field `party-uuid` min-occurs 1]
- **RACI-R9. responsible-role references one role and zero or more parties.** `role-id` points to a declared role; `party-uuid` (0 or more) points to parties. [OSCAL-MD `responsible-role`: flag `role-id`, field `party-uuid`]
- **RACI-R10. Responsibility is relative to its containing object.** A `responsible-party` or `responsible-role` states responsibility for whatever object contains it, and that object also says whether the responsibility is past or intended. [OSCAL-MD `responsible-party` remarks; `responsible-role` remarks]
- **RACI-R11. responsible-role attaches to components and control implementations.** In a component definition it appears on `defined-component`, `implemented-requirement` and `statement`. [OSCAL-CD `defined-component`, `implemented-requirement`, `statement`]
- **RACI-R12. responsible-party attaches to document metadata and actions.** `metadata` holds document-level responsible parties, and each `action` holds the responsible parties that took it. [OSCAL-MD `metadata` model; `action` model]
- **RACI-R13. Party belongs to organizations.** A party (person or organization) references 0 or more organization parties through `member-of-organization`. [OSCAL-MD `party` > `member-of-organization` and its remarks]
- **RACI-R14. Roles and parties are declared once and referenced across documents.** Role ids and party uuids are declared in `metadata` and have cross-instance scope, so linked or imported OSCAL documents can refer to them. [OSCAL-MD `role` flag `id` and `party` flag `uuid` props `identifier-scope`; `member-of-organization` remarks]

## Constraints

- **RACI-C1. Exactly one Accountable per work item.** Every work item has an A, and no more than one. [S1 p. 10 "No A's" row, p. 11 guideline 2; S2 "RACI model" (stated as the view of some theories)]
- **RACI-C2. At least one Responsible per work item.** An item with no R may not get done. [S1 p. 10 "No R's" row; S2 "RACI model"]
- **RACI-C3. Responsible may be shared.** Several roles may hold R on the same item. [S1 p. 5]
- **RACI-C4. One role may be both Accountable and Responsible for an item.** [S1 p. 8 example chart, cells marked "A/R"]
- **RACI-C5. Assign roles, not personal names.** [S1 p. 2 item 2, pp. 6-7 step 3]
- **RACI-C6. Authority accompanies accountability.** The A role has the authority to approve or veto. [S1 p. 5, p. 11 guideline 3]
- **RACI-C7. Consulted input is required before the decision.** C is a predetermined need, not optional input. [S1 p. 5]
- **RACI-C8. Keep Consulted and Informed to a minimum.** [S1 p. 11 guideline 4; p. 10 "Lots of C's" and "Lots of I's" rows]
- **RACI-C9. Work items are specific actions or decisions.** Each starts with an action verb, and generic items are avoided. [S1 p. 6 step 2]
- **RACI-C10. The chart is documented, communicated and kept current.** It's revisited when roles drift or the work changes. [S1 p. 4, p. 7 step 5, p. 11 guidelines 5 and 6]
- **RACI-C11. OSCAL role id and title are required, and role ids are unique in a document.** [OSCAL-MD `role`: flag `id` required, field `title` min-occurs 1; `metadata` constraint `oscal-index-metadata-roles`]
- **RACI-C12. OSCAL party uuid and type are required; type is `person` or `organization`.** [OSCAL-MD `party`: flags `uuid` and `type` required; allowed-values `oscal-metadata-party-type-values`]
- **RACI-C13. responsible-party needs a declared role and at least one party.** `role-id` is required and must match a declared role; `party-uuid` occurs one or more times and must match a declared party. [OSCAL-MD `responsible-party`: `index-has-key` `oscal-metadata-responsible-party-index-metadata-role-id`; `define-field name="party-uuid"` `index-has-key`]
- **RACI-C14. responsible-role needs a role id; parties are optional.** [OSCAL-MD `responsible-role`: flag `role-id` required, `party-uuid` min-occurs 0, and its remarks]
- **RACI-C15. A role id is used at most once per containing object.** Within one object, each `role-id` appears in only one `responsible-party` (or one `responsible-role`); further parties go into that entry. [OSCAL-MD `metadata` constraint `oscal-unique-metadata-responsible-party`; OSCAL-CD `oscal-unique-defined-component-responsible-role`, `oscal-unique-component-definition-implemented-requirement-responsible-role`]
- **RACI-C16. Organizational affiliation targets an organization.** `member-of-organization` must reference a party indexed as `type="organization"`. [OSCAL-MD `member-of-organization` constraint `oscal-index-metadata-party-organizations-uuid`; `metadata` index of the same id]
- **RACI-C17. Standard roles must still be declared.** A role id with OSCAL-defined meaning (such as `content-approver`) has to be declared in `metadata` roles before it is referenced. [OSCAL-MD `role` remarks]
- **RACI-C18. Actions are typed and attributed.** An `action` requires `uuid`, `type` and `system`; types in the OSCAL namespace are limited to `approval` and `request-changes`; its responsible parties must reference declared roles and parties. [OSCAL-MD `action` flags; constraints `oscal-metadata-action-type-values`, `oscal-metadata-action-name-index-metadata-role-id`, `oscal-metadata-action-name-index-metadata-party-uuid`]

## Reading notes

- **PMBOK not seen.** No copy of the 8th or 6th edition was available, so no item quotes, paraphrases or locates PMBOK text beyond the pin given by the approver. [S2] cites PMBOK 5th ed. (2013) sec. 9.1.2.1, p. 262, and the 7th ed. (2021), which suggests the RAM's home has moved between editions; the 8th-edition location needs checking against a copy before approval.
- **"Exactly one Accountable" rests on secondary sources.** [S1] states it as its first rule (one, and only one, A per action or decision) and repeats it as a closing guideline. [S2] hedges it as the view of "some theories" of project management, citing a 2010 Springer proceedings rather than PMBOK. We treat it as common RACI practice, per the approver's decision, and cite OSCAL for the machine-readable side. A PMI blog post and a projectmanagement.com wiki page that search results describe as stating the same rule both refused automated fetches (HTTP 403), so they aren't cited.
- **A and R in one cell.** [S1]'s example marks cells "A/R", while [S2]'s example chart has one letter per cell. RACI-C4 follows [S1]. A model that stores one code per assignment would need two assignments, or a combined code, to say this.
- **OSCAL has no RACI vocabulary.** OSCAL role ids are free tokens (allowed values with `allow-other="yes"`), and nothing in v1.2.3 says a role is the A, C or I for an object. A responsible-party can name several parties for one role, so OSCAL alone doesn't enforce RACI-C1. Mapping RACI codes onto OSCAL roles (as role ids, as `prop`s, or otherwise) is a unification question.
- **responsible-party versus responsible-role.** They differ only in whether at least one party is required (RACI-C13, RACI-C14). responsible-role can name a responsibility before anyone fills it, which is close to RACI's roles-not-names rule (RACI-C5).
- **Intended versus performed.** OSCAL says the containing object decides whether a responsibility has been performed or will be performed (RACI-R10). Under INV-1 only the intended reading fits. `action` (RACI-E17) records an approval or change request that happened, with a date; whether a recorded approval of intent counts as intent or as observation is open.
- **role-id description.** The `role-id` field's description says it references a role "by UUID", but the field is a token and roles have human-oriented ids, not uuids. We read it as a reference by role `id`.
- **Cross-document scope is unfinished in OSCAL.** Several `metadata` constraints carry TODO comments asking whether role and party ids should be unique across imported documents, and the `party-uuid` and `role-id` reference checks note they're affected by cross-document references. intent-spec's change routing across imports depends on exactly this, so OSCAL gives no settled answer.
- **Work item granularity.** RACI rows are activities or decisions in a process; intent-spec wants an A and C for each item of intent (a job, a container, a control, an objective). Whether an item of intent is a RACI work item, or the decision to change it is, is for the unification.
- **Variants.** [S2] lists DACI, PARIS, RACI+F, RASCI and similar (adds Support), RACIO/CAIRO (adds Omitted), RACIQ (adds Quality review) and RACI-VSL (adds Verifier and Signatory). None is part of this reading.
- **Overlap with other anchors.** The OSCAL reading (`oscal.md`) covers the same `role`, `party`, `responsible-party` and `responsible-role` constructs; the two readings must not define them twice in the model (INV-12). C4's person and DFD3's external entity are users or actors of a system, which may or may not be the same thing as a RACI role or OSCAL party. HCGF controls, NIST SP 800-30 risks and NIST SP 800-34 contingency plans each assign roles or owners in their own terms, and OpenSLO, ODI, STRIDE and LINDDUN items will need owners under the accountable goal; how those map to RACI assignments is left to the unification.
