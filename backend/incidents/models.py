"""Data models for ORBIT Incident Grouping & Correlation."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

from backend.detection.models import DetectedAnomaly
from backend.synthetic.models import Subsystem, SyntheticProvenance


@dataclass(frozen=True)
class Incident:
    """A grouped spacecraft incident with preserved detection evidence and correlation."""

    incident_id: str
    spacecraft_id: str
    subsystems: tuple[Subsystem, ...]
    start: int  # 1-based inclusive discrete index
    end: int    # 1-based inclusive discrete index
    severity: Literal["low", "medium", "high", "critical"]
    detection_count: int
    channel_ids: tuple[str, ...]
    contributing_detections: tuple[DetectedAnomaly, ...]
    correlation_reasons: tuple[str, ...]
    correlation_summary: str
    provenance: SyntheticProvenance

    @property
    def length(self) -> int:
        return self.end - self.start + 1


@dataclass(frozen=True)
class IncidentReport:
    """Structured incident report produced from one or more DetectionReports."""

    spacecraft_id: str
    temporal_gap: int
    provenance: SyntheticProvenance
    incidents: tuple[Incident, ...]
