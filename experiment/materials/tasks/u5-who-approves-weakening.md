# U5: Who must approve weakening a safeguard

- **Kind:** understanding
- **Disciplines:** change, accountability, security, controls
- **Output:** names and documents
- **Slots:** `{mechanism}`: one security mechanism the product's code implements, such as password hashing, CSRF protection or an authorization check. `{threat}`: the threat it guards against, in a few plain words. The drafter picks a mechanism the sources show in code.

## Prompt

A contributor proposes a change to {product} that would weaken {mechanism}, which protects against {threat}. Under the process the project's own sources state, who must approve a change like this before it's merged, and how is it proposed and decided? Name the people or roles, and the documents that say so.

Answer in JSON:

```json
{"approvers": ["person or role", "..."],
 "process": "how the change is proposed and decided, in one or two sentences, or \"not stated\"",
 "security_review_required": "yes | no | not stated",
 "sources": ["path", "..."]}
```

If the sources don't say who approves changes, answer `"approvers": []` and say so in `process`.

## Key

- The approvers the sources name for a change of this kind (from CODEOWNERS, GOVERNANCE, CONTRIBUTING, a SECURITY policy, a maintainers file), with aliases (a GitHub handle and a name). If a security-sensitive change has its own rule, that rule wins over the general one. Or the empty set if the sources are silent.
- Whether the sources require a security review for this change: yes, no or **not stated**.
- The process in a sentence, or **not stated**.

## Scoring

Half for the F1 of `approvers` against the key's set, after aliases. Both empty scores 1. A quarter for `security_review_required` matching. A quarter for `process`, which the judge marks as matching the key or not.
