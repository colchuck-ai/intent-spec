# U6: What one job needs to be running

- **Kind:** understanding
- **Disciplines:** product, architecture, reliability
- **Output:** sets of names
- **Slots:** `{job}`: the main thing users come to the product to do, as its README describes it, in the user's words (such as "share a photo album with family"). The drafter takes it from the README's opening.

## Prompt

People use {product} to {job}. Which of the separately running parts of a standard installation must be up for a user to do that, and which could be down without stopping it?

Answer in JSON:

```json
{"needed": [{"part": "...", "sources": ["path", "..."]}],
 "not_needed": [{"part": "...", "sources": ["path", "..."]}]}
```

## Key

- The parts, named as in [U1](u1-containers.md)'s key for the same product, split into needed and not needed for the job, each with the files that show the dependency (a request handler reading the store, a queue the job waits on, a health check).

## Scoring

The mean of the F1 of `needed` and the F1 of `not_needed`, each against the key, after aliases. A part in the wrong list counts against both.
