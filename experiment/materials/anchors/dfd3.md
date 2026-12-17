# DFD3: Adam Shostack's data flow diagram conventions

- **Source:** Adam Shostack, *DFD3*, https://github.com/adamshostack/DFD3, file `README.md` (the repository holds only `README.md`, `LICENSE` and four icon PNGs in `icons/`).
- **Pin:** branch `master` at commit `5f2e79120cc87be79b72f3b8ffd628080a91410d` (2025-09-11, "Update README.md"). No tags exist. `README.md` at that commit has sha256 `fe62efbb080ec7c6bfd872b9da74f5366617af1eb5699c537509baaf880e1485`.
- **License:** BSD-2-Clause ("Copyright (c) 2017, Adam", `LICENSE`).
- **Use:** quote (short, attributed to Shostack, DFD3 `README.md`).
- **Retrieved:** 2026-12-16
- **Bead:** is-7zz.3.3

Citations below name a heading of `README.md` at the pinned commit, with its line number in that file (for example `README.md, Definition 1.2, L22`). The README has three parts: a "Symbols/Elements used" table (L7-L15), a numbered "Definition" list (L19-L31), and "Rationales" (L35-L55).

## Scope

DFD3 answers "where does data flow, and which trust boundaries does it cross?" for intent-spec. Its own stated aim is "just enough information to enable threat modeling and put type information into the picture" (`README.md`, Rationales, L37).

We take:

- the five element kinds (external entity, process, data store, data flow, trust boundary) and what each one covers;
- the relationships DFD3 gives them: flows connect processes to stores, entities and other processes; flows have a direction or are two-way, and may mark which side initiates; boundaries enclose elements;
- the rules on labels, on the closed boundary shape, on the absence of a complex-process kind, and on the optional context diagram;
- the rule that meaning must not depend on color, read as: a fact the model needs must be carried by a named field, not by presentation.

We leave out:

- the drawing notation itself (sharp vs rounded rectangles, drums, arrowheads, solid vs dashed lines, icon files) except as the way DFD3 tells the kinds apart. intent-spec is a data model, not a diagram format, so shapes are rendering, not intent.
- the rationales for shape choices (space efficiency, ease of drawing with software, printing in black and white). They justify notation, not concepts.
- any traffic, connection or data movement observed at runtime. A DFD in intent-spec describes the flows a product is meant to have (INV-1); comparing it with captured traffic is out of scope.
- the threat analysis performed on a DFD. That belongs to the STRIDE and LINDDUN readings; DFD3 itself defines no threat categories.

## Elements

- **DFD-E1. DFD3 diagram (V3 DFD).** A data flow diagram drawn to this definition; the README says it defines a "v3 DFD" "precisely" and that diagramming techniques can be "specified and evolved over time, and labeled with a version." [`README.md`, Goal, L5; Definition 1, L20]
- **DFD-E2. External entity.** "Anything outside your control", for example people and systems run by other organizations "or even divisions"; Definition 1.1 has "a person or code outside your control." Drawn as a sharp-cornered rectangle. Whether something is external depends on whose system is being modelled (the bank's systems are external when modelling Mint). [`README.md`, Symbols/Elements used, row "External entity", L11; Definition 1.1, L21]
- **DFD-E3. Process.** "Any running code which is under your control, including compiled, scripts, shell commands, SQL stored procedures, et cetera." Drawn as a rounded rectangle. [`README.md`, Symbols/Elements used, row "Process", L12; Definition 1.2, L22]
- **DFD-E4. Data store.** "Anywhere data is stored, including files, databases, shared memory, S3, cookies, et cetera." Drawn as a drum. [`README.md`, Symbols/Elements used, row "Data store", L13; Definition 1.3, L23]
- **DFD-E5. Data flow.** "All the ways that processes can talk to data stores, external entities, or each other." Drawn as an arrow; "usually two way (bi-directional)." [`README.md`, Symbols/Elements used, row "Data flows", L14; Definition 1.4, L24]
- **DFD-E6. Trust boundary.** "A closed shape drawn with a dashed or dotted line. Usually a box." [`README.md`, Symbols/Elements used, row "Trust boundary", L15; Definition 1.5, L25]
- **DFD-E7. Label.** Text naming an element; every element "should have a label." [`README.md`, Definition 4, L28]
- **DFD-E8. Origination marker.** A mark on a data flow showing which side starts it: "A dot can be used to represent the origination side" (Definition 1.4), or, in the Rationales, "one arrowhead filled, the other open" to show "initiation of a connection." [`README.md`, Definition 1.4, L24; Rationales, Double headed arrows, L46]
- **DFD-E9. Context diagram.** An optional higher-level diagram: "You may have a context diagram if the system is complex. One is not required." DFD3 does not say what a context diagram contains. [`README.md`, Definition 5, L29]

## Relationships

- **DFD-R1. Data flow connects a process to a data store.** A flow is one of the ways "processes can talk to data stores". [`README.md`, Symbols/Elements used, row "Data flows", L14]
- **DFD-R2. Data flow connects a process to an external entity.** A flow is one of the ways processes "can talk to ... external entities". [`README.md`, Symbols/Elements used, row "Data flows", L14]
- **DFD-R3. Data flow connects a process to another process.** Processes "can talk to ... each other"; Definition 1.2 says processes are "connected by arrows, which can be single or double headed." [`README.md`, Symbols/Elements used, row "Data flows", L14; Definition 1.2, L22]
- **DFD-R4. Data flow has a direction: one way or two way.** Arrows "can be single or double headed"; flows "are usually two way (bi-directional)". A double-headed arrow does not show which side initiates. [`README.md`, Definition 1.2, L22; Definition 1.4, L24; Rationales, Double headed arrows, L46]
- **DFD-R5. Data flow may have an origination side (0..1).** Marked by a dot (DFD-E8) or a filled arrowhead; optional ("can be used"). [`README.md`, Definition 1.4, L24; Rationales, Double headed arrows, L46]
- **DFD-R6. Trust boundary encloses elements.** A boundary is a closed shape, and boxed boundaries "Clearly show what's inside". Which element kinds a boundary may enclose, and whether boundaries may nest or overlap, is not stated. [`README.md`, Definition 1.5, L25; Rationales, Boxed boundaries, L43]
- **DFD-R7. Element has a label (0..1, expected 1).** Applies to "All elements". [`README.md`, Definition 4, L28]
- **DFD-R8. Diagram may have a context diagram (0..1).** Optional, for complex systems. [`README.md`, Definition 5, L29]
- **DFD-R9. Element kind is relative to the modeller's control.** The same real-world system is an external entity or a set of processes and stores depending on whose control it is under, i.e. on which system is being modelled (the Mint and bank example). [`README.md`, Symbols/Elements used, row "External entity", L11]

## Constraints

- **DFD-C1. Exactly five element kinds.** "A V3 DFD uses 5 symbols": external entity, process, data store, data flow, trust boundary. [`README.md`, Definition 1, L20]
- **DFD-C2. No complex or multi-process kind.** "There is no "multi-process" symbol in DFD3"; on complex processes, "I recommend against them." [`README.md`, Definition 2, L26; Rationales, No "Complex Processes", L48-L49]
- **DFD-C3. Every data flow has a process at one end or both (implied).** DFD3 defines data flows only as the ways "processes can talk to data stores, external entities, or each other" (L14). It never states the rule outright, so this is our reading of that definition: a flow directly between two stores, two entities, or an entity and a store is not one of the listed ways. See Reading notes. [`README.md`, Symbols/Elements used, row "Data flows", L14]
- **DFD-C4. Trust boundaries are closed shapes.** "A trust boundary is a closed shape, usually a box", in contrast to arcs, which "often fail" to show what's inside. An open line or arc is not a DFD3 boundary. [`README.md`, Definition 1.5, L25; Rationales, Boxed boundaries, L43]
- **DFD-C5. Boundaries are visually distinct from other lines.** "All lines are solid, except those used for trust boundaries, which are dashed or dotted." [`README.md`, Definition 2, L26]
- **DFD-C6. Meaning must not depend on color.** A DFD3 diagram "must not* depend on the use of color, but can use color for additional information", with must/must not "per IETF norms." [`README.md`, Definition 3, L27; footnote, L31]
- **DFD-C7. Elements should be labelled.** "All elements should have a label" (SHOULD, per IETF norms). [`README.md`, Definition 4, L28; footnote, L31]
- **DFD-C8. A context diagram is optional.** "One is not required." [`README.md`, Definition 5, L29]
- **DFD-C9. External entities are outside the modeller's control; processes are code under it.** The two kinds are split by control, not by whether the thing is a person or software: code "outside your control" is an external entity, "running code which is under your control" is a process. [`README.md`, Symbols/Elements used, rows "External entity" and "Process", L11-L12; Definition 1.1, L21]

## Reading notes

- **The source is short.** DFD3 is one README of about 55 lines. It defines symbols and a handful of drawing rules; it does not define a data flow's payload, protocol, or data classification, attributes on any element, or a diagram's levels beyond the optional context diagram. Anything the model needs beyond that has to come from another anchor or be a departure.
- **Flow rules not stated in DFD3.** Common DFD practice says no store-to-store, entity-to-store, or entity-to-entity flows, i.e. every flow touches a process. DFD3 does not say this in so many words; DFD-C3 is our inference from the data-flow row (L14), and a human approver should decide whether it stands as a constraint or moves here. Definition 1.2 ("They're connected by arrows", L22) is ambiguous: "They" could mean processes, or all elements.
- **Boundary crossing not stated.** DFD3 never says that flows cross trust boundaries, that a boundary is significant only where a flow crosses it, or what makes a boundary a "trust" boundary (a change in privilege, owner or authority). It gives only the shape (closed, dashed or dotted, usually a box) and that it shows "what's inside". The anchor table's question ("which trust boundaries does it cross?") relies on the common practice of deriving crossings from which boundaries enclose each end of a flow. That derivation is our reading, not DFD3 text. Nesting and overlap of boundaries are also not addressed.
- **Two origination conventions.** Definition 1.4 uses a dot on the originating side; the Rationales use one filled and one open arrowhead (L46). The model can treat both as notations for the same fact (DFD-E8), but the source does not reconcile them.
- **Direction of single-headed arrows.** DFD3 allows single-headed arrows (L22) but does not say whether the head shows data direction or initiation. Flows are "usually two way".
- **Stray markup and footnote.** L30 has a stray `</ol>`, and the asterisk on "must not*" (L27) points to the footnote at L31 saying modal verbs follow "IETF norms" (RFC 2119 is not named). Only Definitions 3 and 4 use those verbs; Definitions 1, 2 and 5 are descriptive, and we read them as the definition of the notation rather than as SHOULDs.
- **Control vs trust.** External entity and process are split by control (DFD-C9); trust boundaries are a separate element. DFD3 does not say that every external entity sits outside some boundary, though in practice it usually does.
- **Lineage.** The README says Gane and Sarson used rounded rectangles earlier (Gane and Sarson, *Structured Systems Analysis: Tools and Techniques*, 1979), and cites Richard Botting's CS372 course notes for Yourdon and DeMarco using sharp rectangles for external entities (Rationales, History and Relationships, L54-L55). We did not check those sources. The data store drum replaces the Yourdon parallel lines (L51-L52).
- **Overlap with STRIDE.** DFD3 does not mention STRIDE. In Shostack's book *Threat Modeling: Designing for Security* (Wiley, 2014), STRIDE-per-element maps threat categories to the four DFD element kinds (roughly: external entities to spoofing and repudiation; processes to all six; data stores to tampering, information disclosure and denial of service, plus repudiation for logs; data flows to tampering, information disclosure and denial of service) [unverified: from memory of the book, not checked against the pinned DFD3 source or the book]. That table belongs in the STRIDE reading; the unification will need DFD3's element kinds to be the ones STRIDE-per-element is keyed on. Trust boundaries carry no threats of their own in that scheme but mark where analysis focuses [unverified].
- **Overlap with LINDDUN.** LINDDUN's method also starts from a DFD and maps its privacy threat categories per DFD element type [unverified: general knowledge of LINDDUN, not checked here; the LINDDUN reading should cite its own source]. LINDDUN's DFDs are not specified as DFD3, so element definitions may differ slightly (for example how a user is drawn, and whether LINDDUN adds annotations for personal data). The unification should check whether LINDDUN needs flow or store attributes (personal data categories, data subjects) that DFD3 doesn't have.
- **Overlap with C4.** C4 people and external software systems resemble DFD3 external entities; C4 containers and components resemble processes and data stores (a database container is a store); C4 relationships resemble data flows. But C4 splits by deployable unit and abstraction level, DFD3 by control and by run vs store, and C4 has no trust boundary element. Whether a C4 element and a DFD3 element are one concept (INV-12) is left to the unification.
- **Overlap with OSCAL.** An OSCAL system security plan describes an authorization boundary and data flow, and has components; these resemble DFD3 trust boundaries, flows and processes/stores. Not checked against OSCAL here.
- **Other anchors.** NIST SP 800-30 uses system boundaries and threat sources but no DFD; HCGF controls may scope to boundaries or data stores; OpenSLO and SP 800-34 describe services and dependencies that may map onto processes and flows. RACI ownership would attach to DFD elements like any other item. None of these are decided here.
