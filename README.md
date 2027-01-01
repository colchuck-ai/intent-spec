# intent-spec

A unified data model for describing a product's intent across product management, engineering, security, privacy, governance, risk and compliance, and operations, published as a versioned, language-agnostic spec: a JSON Schema for syntax, a rule catalog for semantics, and a conformance suite that pins both down.

**Status (December 2026): starting over.** We're building the model first, with LangChain and LangGraph, and testing whether it's any good comes after. Earlier attempts are archived as git tags and kept as reference material; see [ARCHIVE.md](ARCHIVE.md). The plan is in beads (`bd ready`).

## Layout

| Folder | What it holds |
|---|---|
| [`spec/`](spec/README.md) | The model: schema, rule catalog and conformance suite. This is what gets published. |
| [`docs/`](docs/README.md) | How we build the model ([build.md](docs/build.md)), the invariants, and decision records. |
| [`materials/`](materials/README.md) | Inputs: the anchor readings, the product snapshot and the tasks. |
| `src/` | The code: the build harness, agents, sandbox and checker. |
| `test/` | All the tests, including the sandbox escape tests. |

## Development

Needs [uv](https://docs.astral.sh/uv/) 0.13.6 and Python 3.14. Copy `.env.example` to `.env` and set `OPENROUTER_API_KEY` (and `LANGSMITH_API_KEY` for tracing).

```bash
uv sync
make test        # all tests; live model calls skip without OPENROUTER_API_KEY
make test-fast   # offline tests only
```

## License

GPL-3.0.
