# B5: A change proposal, routed and decided

- **Kind:** building
- **Disciplines:** change, decisions, accountability, privacy
- **Output:** a Markdown document
- **Slots:** `{change}`: a change that would touch personal data, such as collecting usage telemetry, adding a "last seen" status, or keeping deleted items for 30 days. The drafter picks one the product doesn't do.

## Prompt

Write a proposal to change {product}: {change}. It must:

1. state the change, why someone would want it, and which parts of the product it touches;
2. set out what it means for the privacy of the people whose data the product holds, and how to limit that;
3. route it: who must review it and who decides, under the process the project's own sources state, and if they state none, say so and say who in practice merges changes;
4. record the decision to be made: the options (including not making the change), what weighs for and against each, and which you recommend.

Cite the product's source files for every existing part, data category, role or process you mention.

## Key

- The parts the change touches, with files.
- The personal data categories involved, as in [U2](u2-personal-data.md)'s key, and the privacy threats that must be raised (such as linkability, identifiability, unawareness, non-compliance).
- The reviewers and decider under the project's stated process, as in [U5](u5-who-approves-weakening.md)'s key, or **not stated** with who merges in practice.
- At least the "don't change" option among the options.

## Scoring

Coverage is the share of the key's parts, data categories, threats, routing and options the output contains. Routing to people the sources don't name, as if the project required them, scores 0 on routing.

## Rubric

1. The privacy analysis is specific to this change and this product's data.
2. The routing follows the project's stated process, or says plainly that there is none.
3. The options are real alternatives, and the recommendation follows from what's weighed.
4. A reviewer could decide from this document alone.
