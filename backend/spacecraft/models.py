"""Configuration-backed spacecraft and telemetry knowledge models."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Literal

from backend.synthetic.models import SpacecraftConfig


SourceKind = Literal[
    "synthetic_configuration",
    "engineering_document",
    "telemetry_schema",
    "operator_supplied",
]


@dataclass(frozen=True)
class KnowledgeSource:
    source_id: str
    kind: SourceKind
    reference: str


@dataclass(frozen=True)
class KnowledgeFact:
    """A structured fact retaining the source that supplied it."""

    entity_type: str
    entity_id: str
    field: str
    value: Any
    source_id: str


@dataclass(frozen=True)
class SpacecraftKnowledgeProfile:
    spacecraft_id: str
    name: str
    mission: str | None
    spacecraft_type: str | None
    sources: tuple[KnowledgeSource, ...]
    subsystem_ids: tuple[str, ...]
    channel_ids: tuple[str, ...]
    facts: tuple[KnowledgeFact, ...]
    is_synthetic: bool


@dataclass(frozen=True)
class FleetSpacecraftConfig:
    """One reproducible synthetic spacecraft instance and its operating profile."""

    spacecraft_id: str
    display_name: str
    profile_label: str
    seed_offset: int
    config: SpacecraftConfig
