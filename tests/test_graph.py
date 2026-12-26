"""Offline tests: wiring and request shape, no network."""

import json

from langchain_core.runnables import RunnableLambda

from intent_spec.graph import build_graph
from intent_spec.models import chat_model, structured
from intent_spec.schemas import Finding, Review


def test_graph_runs_its_review_node():
    prompts = []

    def fake(prompt):
        prompts.append(prompt)
        return Review(findings=[Finding(severity="Minor", title="t", detail="d")])

    out = build_graph(RunnableLambda(fake)).invoke({"document": "hello"})
    assert out["review"].findings[0].severity == "Minor"
    assert "hello" in prompts[0]


def test_routing_requires_parameters_and_pins_provider():
    assert chat_model("m", api_key="x").openrouter_provider == {"require_parameters": True}
    assert chat_model("m", provider="anthropic", api_key="x").openrouter_provider == {
        "require_parameters": True,
        "order": ["anthropic"],
        "allow_fallbacks": False,
    }


def test_structured_uses_strict_json_schema():
    bound = structured(chat_model("m", api_key="x"), Review).first
    fmt = bound.kwargs["response_format"]
    assert fmt["type"] == "json_schema"
    assert fmt["json_schema"]["strict"] is True
    schema = json.dumps(fmt["json_schema"]["schema"])
    assert '"additionalProperties": false' in schema


def test_timeout_is_seconds_and_no_retries_by_default():
    cfg = chat_model("m", api_key="x", timeout=30).client.sdk_configuration
    assert cfg.timeout_ms == 30_000
    assert cfg.retry_config.strategy == "none"
