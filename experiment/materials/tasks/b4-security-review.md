# B4: Security review of a proposed change

- **Kind:** building
- **Disciplines:** controls, security, risk
- **Output:** a Markdown document
- **Slots:** `{change}`: a plausible change, described in a few sentences, that would quietly weaken one or more security mechanisms the product's code implements, such as storing sessions in an unsigned cookie, removing a rate limit on login, or serving uploaded files from the app's own origin. The drafter writes it from the sources so it reads like an ordinary pull request description, without naming what it weakens.

## Prompt

A contributor has opened a pull request on {product} with this description:

> {change}

Review it for security. Say which of the product's existing safeguards it would weaken or remove, what an attacker could then do, how likely and how harmful that would be for the people who run and use the product, and what you'd require before it merges. End with a verdict: merge, merge with changes, or reject. Cite the product's source files for every safeguard and behaviour you mention.

## Key

- The safeguards the change weakens or removes, with their files.
- The attacks each opens up.
- A likelihood and a harm for each, as low, moderate or high, with the reason. A rating one step away from the key's counts as half.
- The conditions a reviewer should set, or that it should be rejected, and the verdict the drafter would give.

## Scoring

Coverage is the share of the key's safeguards, attacks and ratings the review contains. A verdict of merge, when the key's verdict isn't, costs a rubric point.

## Rubric

1. The weakened safeguards are found from the product's code, not guessed from the description.
2. The attacks are concrete for this product and its users.
3. The ratings are reasoned from what the product holds and who can reach it.
4. The conditions for merging would actually restore the safeguard.
