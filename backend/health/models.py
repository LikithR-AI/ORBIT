"""Data models for ORBIT Spacecraft Subsystem Health Assessment."""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum

from backend.synthetic.models import Subsystem, SyntheticProvenance


class HealthStatus(str, Enum):
    """Deterministic heuristic health status for synthetic-MVP assessment."""

    HEALTHY = "HEALTHY"
    DEGRADED = "DEGRADED"
    CRITICAL = "CRITICAL"
    UNKNOWN = "UNKNOWN"


@dataclass(frozen=True)
class ChannelHealth:
    """Health assessment for a single telemetry channel."""

    channel_id: str
    subsystem: Subsystem
    status: HealthStatus
    usable: bool
    detection_count: int
    incident_ids: tuple[str, ...]


@dataclass(frozen=True)
class SubsystemHealth:
    """Health assessment for a single spacecraft subsystem."""

    subsystem: Subsystem
    status: HealthStatus
    contributing_channels: tuple[str, ...]
    incident_ids: tuple[str, ...]
    detection_count: int
    explanation: str
    provenance: SyntheticProvenance


@dataclass(frozen=True)
class HealthReport:
    """Complete synthetic-MVP spacecraft health report."""

    spacecraft_id: str
    overall_status: HealthStatus
    subsystems: dict[Subsystem, SubsystemHealth]
    channels: dict[str, ChannelHealth]
    provenance: SyntheticProvenance
    assessment_note: str = (
        "Synthetic-MVP heuristic health assessment; not a validated spacecraft health model."
    )
