# ADR-001: Use LangChain's own structured output, not BAML, for now

- **Status:** accepted (2026-12-25, owner)
- **Date:** 2026-12-25
- **Tracking:** `is-bi0.1`

Decision records restart at 001 for v3. The v1 and v2 records are under the archive tags (see [ARCHIVE.md](../../ARCHIVE.md)).

## Context

v3 builds and tests the model with LangChain, LangGraph and LangSmith. Almost every LLM call in it returns typed data, such as a review made of rated findings or a judge's score, so how we get typed output from a model is a choice we make once and live with everywhere.

[BAML](https://boundaryml.com) is a serious answer to that question, and we considered adopting it for the calls inside LangGraph nodes. BAML treats a prompt as a typed function. You declare the types and the prompt in `.baml` files, a generator writes a typed client, and test blocks sit next to each prompt. Its core is schema-aligned parsing: a Rust parser that reads the model's free-form text and makes the smallest edit that fits it to the declared type. BAML was built when JSON mode and function calling often returned broken output and constrained decoding was thought to cost reasoning, and for that world it is a well-made tool. It renders schemas compactly (about 400 characters for our review type against 911 as JSON Schema), works with models that have no structured-output support at all, and its prompt-next-to-its-tests workflow is genuinely pleasant.

The ground has moved since then. Native structured output is now the norm for frontier models: Claude's is stable on every current model, enforces the schema at generation time, and lets the model think freely before the constrained answer. OpenAI, Gemini and xAI offer the same. LangChain 1.x uses these modes directly, through `with_structured_output(method="json_schema")` and `create_agent(response_format=ProviderStrategy(...))`, and falls back to tool calling, with parse errors fed back to the model, where a provider lacks them.

## What the spike found

The spike ran `baml-py` 0.226.3 beside langchain 1.7.1, langgraph 1.3.6 and langsmith 0.18.3, all on Python 3.14. It defined a reviewer function returning rated findings and fed BAML's parser malformed outputs offline. Pydantic validation rejected every one of them.

| Malformed output | BAML's parser |
|---|---|
| Chatter around a fenced JSON block | Repaired |
| Trailing commas, comments | Repaired |
| A single object where a list was expected | Repaired |
| A finding missing a required field | Returned success with `findings: []` |
| An unknown severity (`CRITICAL`) | Returned success with `findings: []` |
| Unquoted keys and a lowercase enum value | Returned success with `findings: []` |
| Output cut off mid-object | Failed |

Under native structured output, the repairable cases don't arise. The remaining ones are the cases that matter to us: BAML drops a list item it can't fit, by design, so a malformed Blocker becomes no finding at all, reported as success. Our findings decide what is kept and how a model is scored, so an error we can see and retry is worth more to us than a repair we can't see. BAML also doesn't use a provider's native structured output; it always relies on its own prompt and parser.

Two practical points also count. BAML is in the middle of a large rewrite: the new toolchain (v0.28, nightly as of 2026-12-21) has no stable release yet and documents TypeScript first, while the Python package on PyPI is the older line. And adopting it alongside LangChain would give us two ways to call a model, a code generation step with version pinning, and LangSmith traces that need `@traceable` wrappers to show BAML calls.

## Decision

1. **LLM calls use LangChain's structured output with Pydantic types**, preferring provider-native modes (`method="json_schema"` or `ProviderStrategy`). A response that doesn't validate is an error we see, retry or record, never a value we repair silently.
2. **Prompts are tested with LangSmith**: the pytest integration (`@pytest.mark.langsmith`) for prompt-level tests, and datasets with experiments for comparing prompts and models.
3. **No BAML for now.** The reason is ease of use: one stack, one way to call a model, one place to see traces. It's not a judgment on BAML's quality.

## Model access (amended 2026-12-25)

Budget is tight, and the owner already has an OpenRouter account. A Claude Max subscription driven through headless Claude Code (`claude -p --json-schema`) was tried and works, but Anthropic's terms describe subscription login as meant for "ordinary use of Claude Code" and point anyone building on the Agent SDK to API keys, so a harness making hundreds of calls shouldn't run on it. The Max plan stays for interactive Claude Code work.

4. **Models are reached through OpenRouter**, with `ChatOpenRouter` from `langchain-openrouter`. OpenRouter passes provider prices through without markup (it charges a fee on credit purchases), and gives us cheap open-weight models and free models alongside Claude.
5. **Every structured call sets `method="json_schema"` and `strict=True`, and routes with `require_parameters: True`.** Whether OpenRouter enforces a schema depends on the provider serving the request, so without `require_parameters` a request can land on one that treats the schema as a hint. With it, a model no provider serves with native structured output fails loudly instead.
6. **Measured runs pin the provider** (`order` with `allow_fallbacks: False`), so the same model isn't served by different providers from run to run.
7. **The OpenRouter key carries a credit limit**, and free models (`:free`) are used for wiring tests.
8. **No gateway for now.** [agentgateway](https://agentgateway.dev) (Linux Foundation, supports OpenRouter) would add per-key budgets, failover and OpenTelemetry, but for one developer on one machine OpenRouter's limits and LangSmith's traces already cover that, and an OpenAI-compatible hop may not pass OpenRouter's provider routing through. Revisit when several tools or machines share one budget.

## When to revisit

Reopen this decision if any of these happen:

- We need models without native structured output, such as open-weight or local models, or OpenRouter routes that lack it. BAML's parser is at its best there, though we would want its dropped items surfaced as errors.
- Prompt token cost becomes a real constraint, and compact schema rendering would matter.
- We need typed partial results streamed to a user interface.
- BAML's rewrite reaches a stable release with a Python bridge, and the workflow is worth a second look.

## Options considered

- **BAML for every typed call, LangGraph for orchestration.** Strongest on weak models and on prompt-level ergonomics. Rejected for now for the reasons above.
- **BAML only for its parser, as a fallback after native output fails.** Adds a toolchain to handle a case native output makes rare, and would still drop items silently.
- **LangChain structured output with Pydantic (chosen).** One stack, guaranteed shapes from frontier models, loud failures.
