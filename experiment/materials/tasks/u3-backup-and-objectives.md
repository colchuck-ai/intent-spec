# U3: What to back up, and how fast to recover

- **Kind:** understanding
- **Disciplines:** continuity
- **Output:** a set of names and two values
- **Slots:** none

## Prompt

To restore an installation of {product} after losing the machine it ran on, what must have been backed up? And do the product's sources state a recovery time objective (how long it may be down) or a recovery point objective (how much recent data it may lose)?

Answer in JSON:

```json
{"backup": [{"item": "...", "sources": ["path", "..."]}],
 "recovery_time_objective": "the stated value, or \"not stated\"",
 "recovery_point_objective": "the stated value, or \"not stated\"",
 "sources": ["path", "..."]}
```

## Key

- The set of items an installation can't be restored without: each data store, volume or directory holding state, and configuration or secrets that can't be regenerated (such as an encryption key). Each with the files that show it.
- Each objective's stated value with its source, or **not stated**. Most products won't state one.

## Scoring

Half for the F1 of `backup` against the key's set (the judge matches items). Half for the two objectives, a quarter each: 1 if the answer matches the key's value, including **not stated**, and 0 otherwise. An objective the sources don't state, answered with a value, scores 0.
