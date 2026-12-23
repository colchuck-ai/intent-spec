# Conformance suite (draft)

Each case is one YAML or JSON file with a `description` and a `document`.

- `valid/`: the document reports no problem.
- `invalid/`: the document reports exactly the problems in `expect`, and no
  other. Each names a catalog rule (`rule: <id>`) or a JSON pointer into the
  schema to the keyword it breaks (`schema: /properties/id/type`), and a JSON
  pointer into the document to where the problem is (`at`, `""` for the root).
- `resolution/`: the document resolves to `resolved`.

`reference/case.schema.json` defines the form of a case.
