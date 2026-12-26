"""Model access through OpenRouter (ADR-001).

Every structured call uses the provider's native JSON Schema mode with
strict=True, and routes with require_parameters so a request can't land on a
provider that treats the schema as a hint. Measured runs pin the provider.
"""

from typing import Any

from langchain_core.runnables import Runnable
from langchain_openrouter import ChatOpenRouter
from openrouter.utils import BackoffStrategy, RetryConfig
from pydantic import BaseModel

# No retries: the call fails at once and the error is ours to see.
_NO_RETRIES = RetryConfig("none", BackoffStrategy(0, 0, 1, 0), False)


def chat_model(
    model: str,
    *,
    provider: str | None = None,
    timeout: float = 60,
    max_retries: int = 0,
    **kwargs: Any,
) -> ChatOpenRouter:
    """A chat model on OpenRouter.

    provider pins the request to one provider (no fallbacks), so the same
    model isn't served by different providers from run to run. timeout is in
    seconds, per request.

    Works around two langchain-openrouter 0.3.1 bugs: it hands `timeout` to
    the SDK as milliseconds unchanged, and with max_retries=0 it leaves the
    SDK's default retry policy in place, which backs off for up to an hour,
    timeouts included.
    """
    routing: dict[str, Any] = {"require_parameters": True}
    if provider is not None:
        routing |= {"order": [provider], "allow_fallbacks": False}
    llm = ChatOpenRouter(
        model=model,
        openrouter_provider=routing,
        timeout=int(timeout * 1000),
        max_retries=max_retries,
        **kwargs,
    )
    if max_retries == 0:
        llm.client.sdk_configuration.retry_config = _NO_RETRIES
    return llm


def structured[T: BaseModel](model: ChatOpenRouter, schema: type[T]) -> Runnable[Any, T]:
    """model returning schema, through native structured output.

    A response that doesn't validate raises; it is never repaired silently.
    """
    return model.with_structured_output(schema, method="json_schema", strict=True)
