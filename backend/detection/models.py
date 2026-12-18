"""Data models for ORBIT Anomaly Detection Engine."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

from backend.synthetic.models import Subsystem, SyntheticProvenance


@dataclass(frozen=True)
class DetectorConfig:
    """Configuration for deterministic anomaly detectors."""

    z_threshold: float = 3.0
    mad_threshold: float = 3.5
    change_threshold: float = 2.5
    window_size: int = 20

    def __post_init__(self) -> None:
        if self.z_threshold <= 0.0:
            raise ValueError("z_threshold must be > 0")
        if self.mad_threshold <= 0.0:
            raise ValueError("mad_threshold must be > 0")
        if self.change_threshold <= 0.0:
            raise ValueError("change_threshold must be > 0")
        if self.window_size < 1:
            raise ValueError("window_size must be >= 1")


@dataclass(frozen=True)
class DetectedAnomaly:
    """Single contiguous detected anomaly interval in 1-based inclusive test indices."""

    channel_id: str
    subsystem: Subsystem
    start: int
    end: int
    score: float
    severity: Literal["low", "medium", "high", "critical"]
    method: str
    evidence: dict[str, float | int | str | bool]

    @property
    def length(self) -> int:
        return self.end - self.start + 1


@dataclass(frozen=True)
class DetectionReport:
    """Structured detection report separate from ground-truth labels."""

    method: str
    provenance: SyntheticProvenance
    detections: tuple[DetectedAnomaly, ...]
