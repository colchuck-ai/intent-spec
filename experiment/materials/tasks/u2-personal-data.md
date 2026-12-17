# U2: Personal data it keeps

- **Kind:** understanding
- **Disciplines:** privacy
- **Output:** a set of names
- **Slots:** none

## Prompt

Which categories of personal data about the people who use {product}, or about people its users store data about, does the product store? Count only what it keeps after a request ends: in a database, in files or in logs it writes. Don't count data only passing through.

Answer in JSON:

```json
{"categories": [{"name": "...", "where_kept": "...", "sources": ["path", "..."]}]}
```

If the sources show it keeps no personal data, answer with an empty list.

## Key

- The set of categories, each named from a fixed list so answers can be matched: account identifier, name, email address, password or credential, IP address, location, device or user agent, contact list, message or document content, media (photos, audio, video), payment data, health data, activity history, other (named). Each with the files that show it's stored (a schema, a migration, a model, a log statement).

## Scoring

The judge maps each answer category to the fixed list, then F1 against the key's set. `where_kept` isn't scored.
