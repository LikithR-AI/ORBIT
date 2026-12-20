"""Typed outputs and provider contracts for the ORBIT investigation assistant."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Protocol, Sequence


@dataclass(frozen=True)
class AssistantToolCall:
    name: str
    status: str
    reference: str | None = None


@dataclass(frozen=True)
class AssistantResponse:
    query: str
    answer: str
    provider: str
    is_synthetic: bool
    observed_facts: tuple[str, ...]
    retrieved_facts: tuple[dict[str, Any], ...]
    model_outputs: tuple[dict[str, Any], ...]
    hypotheses: tuple[str, ...]
    unknowns: tuple[str, ...]
    recommendations: tuple[str, ...]
    references: tuple[dict[str, str], ...]
    tool_calls: tuple[AssistantToolCall, ...]
    disclaimer: str


class LanguageModelProvider(Protocol):
    """Provider-independent contract; providers receive retrieved evidence only."""

    @property
    def provider_name(self) -> str: ...

    def answer_from_evidence(
        self, query: str, retrieved_evidence: Sequence[dict[str, Any]]
    ) -> str: ...
