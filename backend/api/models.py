"""Request and error models for the ORBIT HTTP API."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

from backend.satellites import SatelliteProfile


@dataclass(frozen=True)
class AnalysisRequest:
    """Validated request parameters for running the synthetic analysis pipeline."""

    spacecraft_id: str = "ORBIT-SYNTH-01"
    seed: int = 42
    train_length: int = 300
    test_length: int = 200
    detector_method: Literal["robust_mad", "statistical_threshold", "causal_change", "neural_classifier"] = "robust_mad"
    normalization_method: Literal["robust_mad_z", "zscore"] = "robust_mad_z"
    temporal_gap: int = 5
    enable_anomalies: bool = True


@dataclass(frozen=True)
class AssistantRequest:
    """Validated read-only question for the evidence-grounded assistant."""

    query: str
    spacecraft_id: str | None = None


@dataclass(frozen=True)
class MLExperimentRequest:
    """Validated request for the reproducible synthetic ML experiment."""

    seed: int = 42


@dataclass(frozen=True)
class SatelliteRegistrationRequest:
    """Validated operator-supplied satellite metadata request."""

    profile: SatelliteProfile


class ApiError(Exception):
    """Structured HTTP API error that never leaks internal tracebacks."""

    def __init__(self, status_code: int, error_code: str, message: str) -> None:
        super().__init__(message)
        self.status_code = status_code
        self.error_code = error_code
        self.message = message
