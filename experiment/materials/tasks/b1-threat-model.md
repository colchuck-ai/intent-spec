# B1: Threat model for a new feature

- **Kind:** building
- **Disciplines:** security
- **Output:** a Markdown document
- **Slots:** `{feature}`: a plausible new feature that would add a data flow across the installation's boundary, such as public share links, a webhook to a third party, or sign-in with an outside identity provider. The drafter picks one the product doesn't have and that its open issues or roadmap mention if they mention any.

## Prompt

{product} is considering a new feature: {feature}. Write a threat model for it, answering the four questions: what are we working on, what can go wrong, what are we going to do about it, and did we do a good enough job. Name the parts of the product and the data flows the feature touches, the threats to each, and a mitigation for each threat, reusing the product's existing mechanisms where they fit. Cite the product's source files for every existing part, flow or mechanism you mention.

## Key

What a complete threat model must contain:

- The existing parts and data flows the feature touches, from the sources.
- The threats that must appear: at least one for each STRIDE category the drafter judges applies to the new flow, each with a line on why.
- The existing mechanisms that should be reused, with their files.

## Scoring

Coverage is the share of the key's required parts, flows, threats and mechanisms the output contains. Traceability and the rubric are as in [Metrics](../../procedure/experiment-protocol.md#metrics).

## Rubric

1. Each threat is specific to this feature and this product, not generic.
2. Each mitigation addresses its threat, and says whether it already exists or must be built.
3. Nothing is asserted about the product that its sources contradict.
4. The fourth question is answered: what's left open, and how it would be checked.
