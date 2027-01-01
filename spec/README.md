# intent-spec

A unified data model for describing a product's intent across product management, engineering, security, privacy, governance, risk and compliance, and operations.

The spec has three parts:

- **Schema**: a JSON Schema that checks a document's syntax.
- **Rule catalog**: the semantic rules a valid document also meets. Every rule has an ID, a severity, a statement and a hint, and reports each problem at a JSON pointer.
- **Conformance suite**: valid and invalid cases that pin both down. Every invalid case names the rule ID or schema path it breaks, so an implementation can check itself against the suite.

The model is still being built, so this folder holds no released version yet.
