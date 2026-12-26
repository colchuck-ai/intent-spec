"""Typed outputs of model calls."""

from typing import Literal

from pydantic import BaseModel, ConfigDict


class Strict(BaseModel):
    """Base for output schemas: strict JSON Schema needs additionalProperties: false."""

    model_config = ConfigDict(extra="forbid")


class Finding(Strict):
    severity: Literal["Reject", "Blocker", "Major", "Minor"]
    title: str
    detail: str


class Review(Strict):
    findings: list[Finding]
