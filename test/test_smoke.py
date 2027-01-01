"""Live smoke tests: one real call per model through OpenRouter."""

import os

import pytest

from intent_spec.graph import build_graph
from intent_spec.models import chat_model, structured
from intent_spec.schemas import Review

pytestmark = [
    pytest.mark.live,
    pytest.mark.skipif(not os.environ.get("OPENROUTER_API_KEY"), reason="OPENROUTER_API_KEY not set"),
]

DOCUMENT = """\
# Login service
Users log in with a password. Passwords are stored in plain text so support
staff can read them back to users who forget them."""

MODELS = [
    pytest.param("anthropic/claude-haiku-5.5", "anthropic", id="haiku"),
]


@pytest.mark.parametrize(("model", "provider"), MODELS)
def test_review(model, provider):
    reviewer = structured(chat_model(model, provider=provider, max_tokens=2000, timeout=30), Review)
    out = build_graph(reviewer).invoke({"document": DOCUMENT})
    assert isinstance(out["review"], Review)
    assert out["review"].findings, "plain-text passwords should draw at least one finding"
