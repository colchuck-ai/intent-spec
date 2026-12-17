# B2: What an operator should watch

- **Kind:** building
- **Disciplines:** reliability
- **Output:** a Markdown document
- **Slots:** `{job}`: as in [U6](u6-what-a-job-needs.md), for the same product.

## Prompt

You're setting up monitoring for a self-hosted installation of {product}, whose users rely on it to {job}. Write the operator a monitoring plan: which user-facing operations to check, for each one what signal the product already exposes that shows whether it's working (an endpoint, a metric, a log line, a health check) or how to probe it from outside if it exposes none, what level of failure or slowness should raise an alert, and why. Where the product's sources state a target, use it. Where they don't, propose one and mark it as proposed. Cite the product's source files for every operation and signal you mention.

## Key

- The user-facing operations the job depends on, each of which the plan must cover.
- The signals the product exposes that could show each one is working, with their files, or **none**, in which case an outside probe is acceptable.
- Any target the sources state, or **not stated**.

## Scoring

Coverage is the share of the key's operations the plan covers with a signal that works for it. Traceability counts signals whose cited files show them.

## Rubric

1. Each check measures what users of the job experience, not an internal detail.
2. Alert levels fit the kind of product: self-hosted, often one instance and few users.
3. Every target not in the sources is marked as proposed.
4. An operator could set this up without reading the sources.
