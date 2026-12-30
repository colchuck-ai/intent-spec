"""Agents are Deep Agents whose every tool runs in the sandbox."""

from __future__ import annotations

from collections.abc import Sequence
from typing import Any

from deepagents import create_deep_agent
from langchain_core.language_models import BaseChatModel

from intent_spec.sandbox import Sandbox


def deep_agent(
    model: BaseChatModel,
    sandbox: Sandbox,
    *,
    system_prompt: str | None = None,
    skills: Sequence[str] = (),
    **kwargs: Any,
):
    """A Deep Agent on model whose file tools and shell run in sandbox.

    model should come from intent_spec.models.chat_model. skills are host
    paths of skill directories; mount them read-only in the sandbox.
    """
    readable = [str(p) for p in sandbox._readable_paths]
    for skill in skills:
        if not sandbox._is_path_readable(skill):
            raise ValueError(f"skill {skill} isn't readable in the sandbox; mount it read_only ({readable})")
    return create_deep_agent(
        model,
        system_prompt=system_prompt,
        backend=sandbox,
        skills=list(skills) or None,
        **kwargs,
    )
