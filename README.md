# intent-spec

A unified data model for describing a product's intent across product management, engineering, security, privacy, governance, risk and compliance, and operations, published as a versioned, language-agnostic spec: a JSON Schema for syntax, a rule catalog for semantics, and a conformance suite that pins both down.

**Status (December 2026): starting over.** Building and testing the model will use LangChain and LangGraph. Earlier attempts are archived as git tags and kept as reference material; see [ARCHIVE.md](ARCHIVE.md). The plan is in beads (`bd ready`).

## Development

Needs [uv](https://docs.astral.sh/uv/) 0.13.6 and Python 3.14. Copy `.env.example` to `.env` and set `OPENROUTER_API_KEY` (and `LANGSMITH_API_KEY` for tracing).

```bash
uv sync
make test        # all tests; live model calls skip without OPENROUTER_API_KEY
make test-fast   # offline tests only
```

## License

GPL-3.0.
