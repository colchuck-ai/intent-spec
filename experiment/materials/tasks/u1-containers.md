# U1: What runs in an installation

- **Kind:** understanding
- **Disciplines:** architecture
- **Output:** a set of names
- **Slots:** none

## Prompt

A standard installation of {product} runs as one or more separately running parts: applications, services, workers and data stores. List every part that the product's own installation instructions run or require, by name. Leave out the operating system, a reverse proxy the instructions call optional, and the user's browser.

Answer in JSON:

```json
{"parts": [{"name": "...", "what_it_is": "application | worker | data store | other", "sources": ["path", "..."]}]}
```

## Key

- The set of parts, each with its name, its kind and the source files that show it (a compose file, a Helm chart, install docs). Aliases for each name: what the product, its docs and its images call it.
- Where the docs give more than one supported installation, the key uses the one the README or install guide puts first, and names it.

## Scoring

F1 of the answer's names against the key's names, after aliases. `what_it_is` isn't scored.
