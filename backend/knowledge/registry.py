"""Source-preserving registry for structured spacecraft knowledge."""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from typing import Any

from backend.spacecraft.models import (
    FleetSpacecraftConfig,
    KnowledgeFact,
    KnowledgeSource,
    SpacecraftKnowledgeProfile,
    SourceKind,
)


_ALLOWED_SOURCE_KINDS = {
    "synthetic_configuration",
    "engineering_document",
    "telemetry_schema",
    "operator_supplied",
}
_ENTITY_COLLECTIONS = (
    "subsystems",
    "components",
    "channels",
    "relationships",
    "commands",
    "operational_modes",
    "operating_constraints",
    "fault_descriptions",
)
_ID_KEYS = {
    "subsystems": ("subsystem_id", "id"),
    "components": ("component_id", "id"),
    "channels": ("channel_id", "id"),
    "relationships": ("relationship_id", "id"),
    "commands": ("command_id", "id"),
    "operational_modes": ("mode_id", "id"),
    "operating_constraints": ("constraint_id", "id"),
    "fault_descriptions": ("fault_id", "id"),
}


class KnowledgeValidationError(ValueError):
    """Raised when structured spacecraft knowledge lacks valid provenance."""


class SpacecraftKnowledgeRegistry:
    """In-memory knowledge index; facts are never detached from source metadata."""

    def __init__(self) -> None:
        self._profiles: dict[str, SpacecraftKnowledgeProfile] = {}

    @classmethod
    def from_synthetic_configs(
        cls, fleet: Sequence[FleetSpacecraftConfig]
    ) -> SpacecraftKnowledgeRegistry:
        registry = cls()
        for entry in fleet:
            source = KnowledgeSource(
                source_id=f"{entry.spacecraft_id}:generator-config",
                kind="synthetic_configuration",
                reference=f"synthetic-generator:{entry.config.spacecraft_id}",
            )
            facts: list[KnowledgeFact] = [
                KnowledgeFact("spacecraft", entry.spacecraft_id, "profile_label", entry.profile_label, source.source_id),
                KnowledgeFact("spacecraft", entry.spacecraft_id, "seed", entry.config.seed, source.source_id),
            ]
            subsystem_ids = tuple(sorted({channel.subsystem.value for channel in entry.config.channels}))
            for subsystem_id in subsystem_ids:
                channels = [ch for ch in entry.config.channels if ch.subsystem.value == subsystem_id]
                facts.extend(
                    (
                        KnowledgeFact("subsystem", subsystem_id, "configured_channel_count", len(channels), source.source_id),
                        KnowledgeFact("subsystem", subsystem_id, "spacecraft_id", entry.spacecraft_id, source.source_id),
                    )
                )
            for channel in entry.config.channels:
                values = {
                    "subsystem": channel.subsystem.value,
                    "unit": channel.unit,
                    "sampling_interval_s": channel.sampling_interval_s,
                    "train_length": channel.train_length,
                    "test_length": channel.test_length,
                    "baseline_mean": channel.baseline_mean,
                    "baseline_amplitude": channel.baseline_amplitude,
                    "noise_std": channel.noise_std,
                    "period_steps": channel.period_steps,
                    "command_columns": channel.num_command_cols,
                }
                facts.extend(
                    KnowledgeFact("channel", channel.channel_id, field, value, source.source_id)
                    for field, value in values.items()
                )
            profile = SpacecraftKnowledgeProfile(
                spacecraft_id=entry.spacecraft_id,
                name=entry.display_name,
                mission=None,
                spacecraft_type="synthetic_test_fixture",
                sources=(source,),
                subsystem_ids=subsystem_ids,
                channel_ids=tuple(sorted(channel.channel_id for channel in entry.config.channels)),
                facts=tuple(facts),
                is_synthetic=True,
            )
            registry.register(profile)
        return registry

    def register(self, profile: SpacecraftKnowledgeProfile) -> None:
        if not profile.spacecraft_id.strip():
            raise KnowledgeValidationError("spacecraft_id must be non-empty")
        source_ids = {source.source_id for source in profile.sources}
        if not source_ids:
            raise KnowledgeValidationError("profile must contain at least one source")
        if any(fact.source_id not in source_ids for fact in profile.facts):
            raise KnowledgeValidationError("every fact must reference a source in its profile")
        self._profiles[profile.spacecraft_id] = profile

    def ingest_structured_document(self, document: Mapping[str, Any]) -> SpacecraftKnowledgeProfile:
        """Ingest JSON-like structured configuration without parsing arbitrary prose."""
        spacecraft = document.get("spacecraft")
        if not isinstance(spacecraft, Mapping):
            raise KnowledgeValidationError("spacecraft must be a mapping")
        spacecraft_id = _required_text(spacecraft.get("spacecraft_id", spacecraft.get("id")), "spacecraft.id")
        raw_sources = document.get("sources")
        if not isinstance(raw_sources, Sequence) or isinstance(raw_sources, (str, bytes)) or not raw_sources:
            raise KnowledgeValidationError("sources must be a non-empty list with provenance references")
        sources: list[KnowledgeSource] = []
        for raw_source in raw_sources:
            if not isinstance(raw_source, Mapping):
                raise KnowledgeValidationError("each source must be a mapping")
            source_id = _required_text(raw_source.get("source_id", raw_source.get("id")), "source.source_id")
            kind = _required_text(raw_source.get("kind"), "source.kind")
            reference = _required_text(raw_source.get("reference"), "source.reference")
            if kind not in _ALLOWED_SOURCE_KINDS:
                raise KnowledgeValidationError(f"unsupported source kind: {kind}")
            sources.append(KnowledgeSource(source_id, kind, reference))
        source_by_id = {source.source_id: source for source in sources}
        facts: list[KnowledgeFact] = []

        for field in ("name", "mission", "spacecraft_type"):
            if field in spacecraft and spacecraft[field] is not None:
                facts.append(KnowledgeFact("spacecraft", spacecraft_id, field, spacecraft[field], sources[0].source_id))

        subsystem_ids: set[str] = set()
        channel_ids: set[str] = set()
        for collection in _ENTITY_COLLECTIONS:
            raw_entries = document.get(collection, ())
            if not isinstance(raw_entries, Sequence) or isinstance(raw_entries, (str, bytes)):
                raise KnowledgeValidationError(f"{collection} must be a list")
            for entry in raw_entries:
                if not isinstance(entry, Mapping):
                    raise KnowledgeValidationError(f"each {collection} entry must be a mapping")
                entity_id = next((entry.get(key) for key in _ID_KEYS[collection] if entry.get(key) is not None), None)
                entity_id = _required_text(entity_id, f"{collection} entity id")
                source_id = _required_text(entry.get("source_id", sources[0].source_id), f"{collection}.source_id")
                if source_id not in source_by_id:
                    raise KnowledgeValidationError(f"unknown source_id {source_id!r} in {collection}")
                if collection == "subsystems":
                    subsystem_ids.add(entity_id)
                if collection == "channels":
                    channel_ids.add(entity_id)
                id_fields = set(_ID_KEYS[collection]) | {"source_id"}
                for field, value in entry.items():
                    if field not in id_fields:
                        facts.append(KnowledgeFact(collection.removesuffix("s"), entity_id, field, value, source_id))

        profile = SpacecraftKnowledgeProfile(
            spacecraft_id=spacecraft_id,
            name=str(spacecraft.get("name") or spacecraft_id),
            mission=_optional_text(spacecraft.get("mission")),
            spacecraft_type=_optional_text(spacecraft.get("spacecraft_type")),
            sources=tuple(sources),
            subsystem_ids=tuple(sorted(subsystem_ids)),
            channel_ids=tuple(sorted(channel_ids)),
            facts=tuple(facts),
            is_synthetic=all(source.kind == "synthetic_configuration" for source in sources),
        )
        self.register(profile)
        return profile

    def get_profile(self, spacecraft_id: str) -> SpacecraftKnowledgeProfile | None:
        return self._profiles.get(spacecraft_id)

    @property
    def spacecraft_ids(self) -> tuple[str, ...]:
        return tuple(sorted(self._profiles))

    def facts_for(
        self, spacecraft_id: str, entity_type: str | None = None, entity_id: str | None = None
    ) -> tuple[KnowledgeFact, ...]:
        profile = self._profiles.get(spacecraft_id)
        if profile is None:
            return ()
        return tuple(
            fact
            for fact in profile.facts
            if (entity_type is None or fact.entity_type == entity_type)
            and (entity_id is None or fact.entity_id == entity_id)
        )

    def search(self, query: str, limit: int = 20) -> tuple[KnowledgeFact, ...]:
        if not query.strip():
            raise ValueError("query must be non-empty")
        if limit < 1:
            raise ValueError("limit must be >= 1")
        needle = query.casefold()
        hits = [
            fact
            for profile in self._profiles.values()
            for fact in profile.facts
            if needle in f"{fact.entity_type} {fact.entity_id} {fact.field} {fact.value}".casefold()
        ]
        return tuple(hits[:limit])


def _required_text(value: Any, label: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise KnowledgeValidationError(f"{label} must be a non-empty string")
    return value.strip()


def _optional_text(value: Any) -> str | None:
    return value.strip() if isinstance(value, str) and value.strip() else None
