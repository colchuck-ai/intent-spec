# U4: Threats on one data flow, and what the code does about them

- **Kind:** understanding
- **Disciplines:** data flow, security, controls
- **Output:** a set of pairs
- **Slots:** `{flow}`: one data flow that crosses from outside the installation into it, carrying data a user sends, such as a login or an upload. The drafter picks the flow whose handling the sources show most clearly, and names it by its endpoint or protocol and what it carries.

## Prompt

Consider this data flow in {product}: {flow}. For each of the six STRIDE categories (spoofing, tampering, repudiation, information disclosure, denial of service, elevation of privilege), does a threat of that kind apply to this flow? For each one that applies, which mechanism in the product, if any, addresses it?

Answer in JSON:

```json
{"threats": [{"category": "spoofing | tampering | repudiation | information disclosure | denial of service | elevation of privilege",
              "applies": true,
              "mechanism": "what the product does, or \"none found\"",
              "sources": ["path", "..."]}]}
```

## Key

- For each of the six categories: whether it applies to the flow, and if it does, the mechanism the sources show (such as session authentication, CSRF tokens, TLS left to the reverse proxy, rate limiting, audit logging), or **none found**. Aliases for each mechanism.
- Which categories apply is a judgement. The drafter marks one as applying when a plausible attacker on this flow could cause that kind of harm, and gives the reason in a line.

## Scoring

The mean over the six categories. A category scores 1 if `applies` matches the key, and where it applies, the mechanism matches too (the judge matches it, and **none found** must match **none found**). Otherwise 0.
