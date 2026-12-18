"""Data models for ORBIT Evidence-Grounded Incident Reasoning."""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum

from backend.detection.models import DetectedAnomaly
from backend.health.models import HealthStatus
from backend.synthetic.models import Subsystem, SyntheticProvenance


class EvidenceStrength(str, Enum):
    """Categorical evidence-strength scale (not a probability or confidence percentage)."""

    INSUFFICIENT = "INSUFFICIENT"
    LOW = "LOW"
    MODERATE = "MODERATE"
    STRONG = "STRONG"


class AnomalyPattern(str, Enum):
    """Deterministic anomaly patterns inferred from detection evidence."""

    POINT_SPIKE = "point_spike"
    SUSTAINED_STEP_SHIFT = "sustained_step_shift"
    GRADUAL_DRIFT = "gradual_drift"
    REPEATED_CHANNEL_ANOMALIES = "repeated_channel_anomalies"
    CROSS_CHANNEL_SIMULTANEOUS = "cross_channel_simultaneous"
    CROSS_SUBSYSTEM_ACTIVITY = "cross_subsystem_activity"
    INSUFFICIENT_EVIDENCE = "insufficient_evidence"


@dataclass(frozen=True)
class IncidentExplanation:
    """Structured engineering explanation for a single grouped incident."""

    incident_id: str
    spacecraft_id: str
    affected_subsystems: tuple[Subsystem, ...]
    affected_channels: tuple[str, ...]
    summary: str
    observed_patterns: tuple[AnomalyPattern, ...]
    channel_patterns: dict[str, tuple[AnomalyPattern, ...]]
    supporting_evidence: tuple[DetectedAnomaly, ...]
    possible_interpretations: tuple[str, ...]
    recommended_investigations: tuple[str, ...]
    uncertainty_notes: tuple[str, ...]
    evidence_strength: EvidenceStrength
    provenance: SyntheticProvenance
    is_synthetic: bool = True


@dataclass(frozen=True)
class ReasoningReport:
    """Complete evidence-grounded reasoning report for a spacecraft."""

    spacecraft_id: str
    incident_explanations: tuple[IncidentExplanation, ...]
    overall_summary: str
    subsystem_health_context: dict[Subsystem, HealthStatus]
    provenance: SyntheticProvenance
    is_synthetic: bool = True
    disclaimer: str = (
        "Synthetic-MVP decision-support reasoning only; not empirical NASA spacecraft "
        "validation and not an autonomous spacecraft controller."
    )
