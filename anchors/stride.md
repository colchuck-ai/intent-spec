# STRIDE, with Shostack's Four Question Framework

- **Source:**
  - [TM14] Adam Shostack, *Threat Modeling: Designing for Security*, John Wiley & Sons, 2014 (1st edition). Primary source for STRIDE, STRIDE-per-element, STRIDE-per-interaction, ways of addressing threats and validation.
  - [4QF] Adam Shostack, "Shostack's Four Question Frame for Threat Modeling", `README.md` in https://github.com/adamshostack/4QuestionFrame. Primary source for the current wording of the four questions.
  - [TMM] Threat Modeling Manifesto working group, *Threat Modeling Manifesto*, release `1` (https://github.com/Threat-Modeling-Manifesto/threat-modeling-manifesto/releases/download/1/threat-modeling-manifesto.pdf). Supporting source only.
- **Pin:**
  - [TM14]: 1st edition, 2014. Not downloaded; no copy was available to this reading.
  - [4QF]: commit `e32a32b86d49419c32cad51e56a06bcc08327868` (2026-05-29). The commit holds one file, `README.md`, sha256 `e0df94db9855f1a2902fcdb286d97ebcfa25dc5573178e2d2466352d383c0c53`.
  - [TMM]: release tag `1`, `threat-modeling-manifesto.pdf`, sha256 `3401c62abb425714906ed8f2383b37bf301d4e248905e3bc443378337f91bf77`.
- **License:** [TM14] all rights reserved (Wiley). [4QF] the author asks that the questions be treated as CC BY if a license is needed. [TMM] CC BY 4.0.
- **Use:** paraphrase only for [TM14]. Quote (short, attributed) for [4QF] and [TMM].
- **Retrieved:** 2026-12-16
- **Bead:** is-7zz.3.4

## Scope

STRIDE answers "What can go wrong?" for intent-spec: it names the kinds of security threat a product's design is exposed to, says which kinds apply to which parts of a data flow model, and connects each threat to the security property it violates. The Four Question Framework places that question between a description of the system ("What are we working on?") and the decisions taken in response ("What are we going to do about it?", "Did we do a good job?").

We take:

- the four questions as the frame that ties a system description, its threats, the responses to them and their validation together;
- the six STRIDE categories and the six security properties they violate;
- STRIDE-per-element (which categories apply to external entities, processes, data stores and data flows) and STRIDE-per-interaction;
- threat, mitigation and the four response strategies (mitigate, eliminate, transfer, accept);
- validation as a stated part of the threat model: what is to be checked to show threats are addressed.

We leave out:

- observed runtime facts: attacks seen in production, incident records, pen test or bug bounty findings, and test results showing a mitigation works (INV-1). The intent that a threat is to be validated, and how, stays in; the observed outcome does not;
- process steps that aren't part of a product's described intent: who attends a threat modeling session, whiteboarding, the Elevation of Privilege card game, bug bar and triage workflow, tool choice;
- the book's other ways of finding threats (attack trees, attack libraries, privacy tools) and its technology-specific chapters. Privacy threats have their own anchor (LINDDUN);
- the catalogue of specific defensive technologies in [TM14]. We take the idea that a mitigation defends a property, not the list of products and protocols.

## Elements

- **STRIDE-E1. Four Question Framework.** Shostack's frame for threat modeling, made of four questions, quoted from [4QF]: "What are we working on?", "What can go wrong?", "What are we going to do about it?", "Did we do a good job?". [4QF, numbered list at top of README; TM14, ch. 1 "Dive In and Threat Model!" [unverified]]
- **STRIDE-E2. Threat model.** The recorded answers to the four questions for a system: a description of the system, the threats found, what is to be done about each, and the check on that work. [TMM] defines threat modeling as "analyzing representations of a system to highlight concerns about security and privacy characteristics". [TMM, "What is threat modeling?"; TM14, ch. 1 [unverified]]
- **STRIDE-E3. System model.** The answer to "What are we working on?": one or more representations of the system, most often a data flow diagram, that the threat analysis runs over. [4QF, question 1; TMM, "What is threat modeling?"; TM14, ch. 2 "Strategies for Threat Modeling" [unverified]]
- **STRIDE-E4. External entity.** A DFD element for a person or system outside the system's control that exchanges data with it. The 2006 MSDN article (see Reading notes) calls it an interactor. [TM14, ch. 2 [unverified]]
- **STRIDE-E5. Process.** A DFD element for code or a computation that the system runs and that acts on data. [TM14, ch. 2 [unverified]]
- **STRIDE-E6. Data store.** A DFD element for data at rest: files, databases, registry keys and similar. [TM14, ch. 2 [unverified]]
- **STRIDE-E7. Data flow.** A DFD element for data in motion between two other elements. [TM14, ch. 2 [unverified]]
- **STRIDE-E8. Trust boundary.** A line on the system model that separates parts under different levels of trust or control; data flows cross it. [TM14, ch. 2 [unverified]]
- **STRIDE-E9. Threat.** A specific way something can go wrong with the system's security, found by asking "What can go wrong?" about the system model. In STRIDE a threat is a violation of one of the security properties (E16 to E21). [4QF, question 2; TMM, "Why threat model?"; TM14, ch. 3 "STRIDE" [unverified]]
- **STRIDE-E10. Spoofing.** Threat category: pretending to be something or someone other than yourself. Violates authentication (E16). [TM14, ch. 3, "Spoofing Threats" [unverified]]
- **STRIDE-E11. Tampering.** Threat category: modifying something you aren't supposed to modify, such as data on disk, in memory or on a network. Violates integrity (E17). [TM14, ch. 3, "Tampering Threats" [unverified]]
- **STRIDE-E12. Repudiation.** Threat category: claiming not to have done something, or not being held responsible for it, whether or not it was done. Violates non-repudiation (E18). [TM14, ch. 3, "Repudiation Threats" [unverified]]
- **STRIDE-E13. Information disclosure.** Threat category: exposing information to someone not authorized to see it. Violates confidentiality (E19). [TM14, ch. 3, "Information Disclosure Threats" [unverified]]
- **STRIDE-E14. Denial of service.** Threat category: absorbing or blocking resources needed to provide a service. Violates availability (E20). [TM14, ch. 3, "Denial of Service Threats" [unverified]]
- **STRIDE-E15. Elevation of privilege.** Threat category: being able to do something one isn't authorized to do. Violates authorization (E21). [TM14, ch. 3, "Elevation of Privilege Threats" [unverified]]
- **STRIDE-E16. Authentication.** Security property: a party or element is who or what it claims to be. [TM14, ch. 3 [unverified]]
- **STRIDE-E17. Integrity.** Security property: data and code are not modified without authorization. [TM14, ch. 3 [unverified]]
- **STRIDE-E18. Non-repudiation.** Security property: an actor can't plausibly deny an action it took. [TM14, ch. 3 [unverified]]
- **STRIDE-E19. Confidentiality.** Security property: information is disclosed only to those authorized to see it. [TM14, ch. 3 [unverified]]
- **STRIDE-E20. Availability.** Security property: the system is ready and usable for the service it provides. [TM14, ch. 3 [unverified]]
- **STRIDE-E21. Authorization.** Security property: an actor can do only what it has been allowed to do. [TM14, ch. 3 [unverified]]
- **STRIDE-E22. STRIDE-per-element.** The STRIDE variant that applies to each element of the system model only the categories that a fixed chart assigns to its element type (R7 to R10). [TM14, ch. 3, "STRIDE Variants" [unverified]]
- **STRIDE-E23. STRIDE-per-interaction.** The STRIDE variant that enumerates threats per interaction (E24) instead of per element. [TM14, ch. 3, "STRIDE Variants" [unverified]]
- **STRIDE-E24. Interaction.** A tuple of origin, destination and the data flow between them, the unit of analysis in STRIDE-per-interaction. [TM14, ch. 3, "STRIDE Variants" [unverified]]
- **STRIDE-E25. Response.** The decision on what to do about a threat, the answer to "What are we going to do about it?". One of four strategies: mitigate (make the threat harder or less harmful to carry out, usually by adding a control or feature), eliminate (remove the feature or element the threat depends on), transfer (make another party responsible, such as an operating system, a provider or the user), accept (decide to live with the threat). [4QF, question 3; TM14, ch. 1 [unverified]]
- **STRIDE-E26. Mitigation.** A concrete control, feature or design change that carries out a mitigate response by protecting the property the threat would violate. [TM14, ch. 8 "Defensive Tactics and Technologies" [unverified]]
- **STRIDE-E27. Validation.** The answer to "Did we do a good job?": the check that the system model matches the system, that threats were found, and that each threat has a response that has been carried out and tested. [4QF, question 4; TM14, ch. 10 "Validating That Threats Are Addressed" [unverified]]

## Relationships

- **STRIDE-R1. Threat model answers the four questions.** A threat model (E2) has one system model (E3) answering question 1, zero or more threats (E9) answering question 2, a response (E25) per threat answering question 3, and validation (E27) answering question 4. [4QF, numbered list; TM14, ch. 1 [unverified]]
- **STRIDE-R2. System model contains DFD elements.** A system model (E3) contains external entities (E4), processes (E5), data stores (E6), data flows (E7) and trust boundaries (E8), each zero or more. [TM14, ch. 2 [unverified]]
- **STRIDE-R3. Data flow connects two elements.** A data flow (E7) goes from exactly one source element to exactly one destination element, each an external entity, process or data store. [TM14, ch. 2 [unverified]]
- **STRIDE-R4. Data flow crosses trust boundary.** A data flow (E7) crosses zero or more trust boundaries (E8); a trust boundary is crossed by one or more data flows. [TM14, ch. 2 [unverified]]
- **STRIDE-R5. Category violates property.** Each STRIDE category violates exactly one security property and each property is violated by exactly one category: spoofing to authentication, tampering to integrity, repudiation to non-repudiation, information disclosure to confidentiality, denial of service to availability, elevation of privilege to authorization. [TM14, ch. 3 [unverified]]
- **STRIDE-R6. Threat classified by category.** A threat (E9) is classified under one or more STRIDE categories (E10 to E15). [TM14, ch. 3 [unverified]]
- **STRIDE-R7. External entity: spoofing and repudiation.** Under STRIDE-per-element, spoofing (E10) and repudiation (E12) apply to an external entity (E4). [TM14, ch. 3, "STRIDE-per-Element" [unverified]]
- **STRIDE-R8. Process: all six categories.** Under STRIDE-per-element, all six categories (E10 to E15) apply to a process (E5). [TM14, ch. 3, "STRIDE-per-Element" [unverified]]
- **STRIDE-R9. Data store: tampering, information disclosure, denial of service, and conditionally repudiation.** Under STRIDE-per-element, tampering (E11), information disclosure (E13) and denial of service (E14) apply to a data store (E6). Repudiation (E12) applies when the store holds logs or audit data (C4). [TM14, ch. 3, "STRIDE-per-Element" [unverified]]
- **STRIDE-R10. Data flow: tampering, information disclosure, denial of service.** Under STRIDE-per-element, tampering (E11), information disclosure (E13) and denial of service (E14) apply to a data flow (E7). [TM14, ch. 3, "STRIDE-per-Element" [unverified]]
- **STRIDE-R11. Threat against element.** Under STRIDE-per-element a threat (E9) is against exactly one element (E4 to E7) of the system model; an element has zero or more threats. [TM14, ch. 3 [unverified]]
- **STRIDE-R12. Interaction composed of elements and flow.** An interaction (E24) has one origin element, one destination element and one data flow (E7) between them. [TM14, ch. 3, "STRIDE-per-Interaction" [unverified]]
- **STRIDE-R13. Threat against interaction.** Under STRIDE-per-interaction a threat (E9) is against one interaction (E24); an interaction has zero or more threats. [TM14, ch. 3, "STRIDE-per-Interaction" [unverified]]
- **STRIDE-R14. Threat has response.** Each threat (E9) has one response (E25). [4QF, question 3; TM14, ch. 1 [unverified]]
- **STRIDE-R15. Mitigate response realized by mitigations.** A response of mitigate (E25) is carried out by one or more mitigations (E26); a mitigation may address more than one threat. [TM14, ch. 8 [unverified]]
- **STRIDE-R16. Mitigation protects property.** A mitigation (E26) protects one or more security properties (E16 to E21), and so counters threats of the matching category under R5. [TM14, ch. 8 [unverified]]
- **STRIDE-R17. Validation checks the model, threats and responses.** Validation (E27) applies to the system model (E3), the set of threats (E9) and each response (E25) with its mitigations (E26). [TM14, ch. 10 [unverified]]

## Constraints

- **STRIDE-C1. All four questions get an answer.** A threat model covers all four questions; a list of threats with no response or no validation is not a complete threat model. [4QF, numbered list; TM14, ch. 1 [unverified]]
- **STRIDE-C2. The system model is any useful representation.** Question 1 may be answered with a DFD or other representations, and several representations may be used for one system. [TMM] states the anti-pattern "Perfect Representation": "there is no single ideal view". [TMM, "These anti-patterns inhibit threat modeling", Perfect Representation; TM14, ch. 2 [unverified]]
- **STRIDE-C3. STRIDE-per-element coverage.** Analysis with STRIDE-per-element is complete when every external entity, process, data store and data flow in the system model has been considered against each category that applies to its type (R7 to R10). [TM14, ch. 3, "STRIDE-per-Element" [unverified]]
- **STRIDE-C4. Repudiation against a data store needs logs.** Repudiation is considered against a data store only when the store holds logs or other audit data that could be used to settle a dispute about who did what. [TM14, ch. 3, "STRIDE-per-Element" [unverified]]
- **STRIDE-C5. Trust boundaries are not analysed as elements.** The STRIDE-per-element chart has no row for trust boundaries; threats are found on the elements and flows at and across them, and flows that cross a boundary get more attention. [TM14, ch. 2 and ch. 3 [unverified]]
- **STRIDE-C6. Category is an aid, not a taxonomy.** The purpose of the categories is to find threats; a threat that fits more than one category, or where the category is arguable, is still recorded, and getting the category right matters less than finding the threat. [TM14, ch. 3 [unverified]]
- **STRIDE-C7. Every threat gets a response.** Each threat found is given one of the four responses (mitigate, eliminate, transfer, accept); none is left unaddressed. [4QF, question 3; TM14, ch. 1 [unverified]]
- **STRIDE-C8. Accepting a threat is an explicit decision.** Accept is a recorded choice for a particular threat, not the default for threats with no other response. [TM14, ch. 1 and ch. 9 "Trade-Offs When Addressing Threats" [unverified]]
- **STRIDE-C9. Prefer standard mitigations.** A mitigate response should use well-tested, standard defenses for the property at risk over newly invented ones. [TM14, ch. 8 [unverified]]
- **STRIDE-C10. Validation covers model, threats and responses.** Validation checks that the system model matches what is being worked on, that threats were looked for, and that each threat's response has been carried out and tested. [4QF, question 4; TM14, ch. 10 [unverified]]
- **STRIDE-C11. The threat model follows design changes.** Threat modeling is done early and repeated as the design changes, each pass scoped to a manageable part of the system. [TMM] Principles: threat modeling must "follow design changes in iterations that are each scoped to manageable portions of the system". [TMM, "Principles"]

## Reading notes

- **Book not seen.** No copy of [TM14] was available, so every [TM14] citation is [unverified] and is at chapter level only; no table or page numbers are given. Chapter titles are from memory of the book's table of contents and must be checked. The secondary sources used were: Hernan, Lambert, Ostwald and Shostack, "Uncover Security Design Flaws Using The STRIDE Approach", *MSDN Magazine*, November 2006 (archived at web.archive.org/web/20070303103639/http://msdn.microsoft.com/msdnmag/issues/06/11/ThreatModeling/default.aspx), which gives the property mapping (its Figure 3) and the per-element coverage rule (tampering, information disclosure and denial of service for data flows and data stores; all six for processes; spoofing and repudiation for interactors); Shostack, "Understanding the Four-Question Framework for Threat Modeling", white paper #5, November 2024, which lists mitigate, eliminate, accept and transfer and describes question 4 as starting out meaning validation; and Microsoft Learn, "Microsoft Threat Modeling Tool threats" (last updated 2022-08-25), for the category definitions. Items E10 to E21, R5, R7 to R10 and C3 to C4 rest on these; the conditional repudiation on data stores (C4) is not in the MSDN article and comes from memory of the book's chart.
- **Second edition.** A 2nd edition of [TM14] is due around 2027-02. Re-pinning to it is an apparatus change and starts a new run (README, Numbering).
- **Wording of the questions.** [4QF] records that the questions changed after the book: "we" replaced "you", "are" replaced "should" in question 3, "working on" replaced "building", and the wording was simplified. We use the [4QF] form. [TMM] asks question 4 as "Did we do a good enough job?"; [4QF] notes this and keeps the terse form. These are the same question for our purposes.
- **Question 4 has two senses.** [4QF] and the 2024 white paper treat "did we do a good job" as both validation of this threat model and reflection on whether the practice is worth it. Only the first is product intent; the second is about the team's process and is out of scope.
- **Response strategies.** The four (mitigate, eliminate, transfer, accept) are from the brief, the white paper and memory of [TM14] ch. 1. [TM14] ch. 9 may discuss risk-management approaches with a different or longer list (for example avoid or ignore); check before approval. NIST SP 800-30/800-39 use accept, avoid, mitigate, share or transfer. A later unification will have to line these up; we don't here.
- **Threat versus risk.** STRIDE names threats and does not rate them. Likelihood, impact and risk level come from NIST SP 800-30, whose "threat event" and "threat source" don't map one-to-one onto a STRIDE threat. [TM14] mentions bug bars and DREAD-like scoring; we leave rating to SP 800-30.
- **DFD overlap.** E4 to E8 and R2 to R4 are DFD concepts. DFD3 (also Shostack's) is the anchor for them; this reading lists them only because STRIDE-per-element is defined over them. A unification must make the DFD3 items and these the same entities (INV-12). The MSDN article's "interactor" is the book's "external entity".
- **C4 overlap.** C4 also answers "What are we working on?" with containers and components. Whether a C4 container is a DFD process, and where C4 relationships stand for data flows, is open.
- **LINDDUN overlap.** LINDDUN reuses the same DFD element types and a per-element mapping chart for privacy threat categories, and its authors are among the [TMM] authors. Threat, response and mitigation likely need to be shared between the two readings.
- **Controls overlap.** A mitigation (E26) is close to a control in HCGF and OSCAL. Whether a mitigation is a control, an implementation of one, or a separate thing is left to unification.
- **Availability overlap.** Denial of service violates availability, which OpenSLO (objectives) and NIST SP 800-34 (continuity and recovery) also address. STRIDE treats availability only as something an attacker can deny.
- **Accountability overlap.** Who decides to accept or transfer a threat, and who owns a mitigation, is a RACI question. STRIDE's "we" in the questions doesn't assign anyone.
- **Threats chaining.** The MSDN article notes that one threat can lead to another (spoofing an administrator to cause denial of service). The book may say the same; we haven't made it an item.
- **Exit criteria.** From memory, [TM14] ch. 3 gives exit criteria for STRIDE such as having a threat of each category, or a threat per element. Not confirmed, so not an item; check against the book.
- **Other variants.** [TM14] ch. 3 also describes DESIST, a renaming of the categories. It adds nothing to the model and is not an item. Shostack's 2023 book *Threats: What Every Engineer Should Learn From Star Wars* expands STRIDE; it is not pinned.
