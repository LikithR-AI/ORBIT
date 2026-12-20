"""Input validation and JSON serialization helpers for ORBIT HTTP API."""

from __future__ import annotations

import dataclasses
from enum import Enum
from typing import Any

from backend.api.models import (
    AnalysisRequest,
    ApiError,
    AssistantRequest,
    MLExperimentRequest,
    SatelliteRegistrationRequest,
)
from backend.satellites import SatelliteChannel, SatelliteProfile

_VALID_DETECTORS = ("robust_mad", "statistical_threshold", "causal_change", "neural_classifier")
_VALID_NORMS = ("robust_mad_z", "zscore")


def parse_analysis_request(payload: Any) -> AnalysisRequest:
    """Validate and parse a JSON object into an AnalysisRequest."""
    if not isinstance(payload, dict):
        raise ApiError(400, "INVALID_JSON", "Request body must be a JSON object.")

    spacecraft_id = payload.get("spacecraft_id", "ORBIT-SYNTH-01")
    if not isinstance(spacecraft_id, str) or not spacecraft_id.strip():
        raise ApiError(400, "INVALID_PARAMETER", "spacecraft_id must be a non-empty string.")

    seed = payload.get("seed", 42)
    if not isinstance(seed, int) or isinstance(seed, bool):
        raise ApiError(400, "INVALID_PARAMETER", "seed must be an integer.")

    train_length = payload.get("train_length", 300)
    if not isinstance(train_length, int) or isinstance(train_length, bool) or train_length < 10:
        raise ApiError(400, "INVALID_PARAMETER", "train_length must be an integer >= 10.")

    test_length = payload.get("test_length", 200)
    if not isinstance(test_length, int) or isinstance(test_length, bool) or test_length < 10:
        raise ApiError(400, "INVALID_PARAMETER", "test_length must be an integer >= 10.")

    detector_method = payload.get("detector_method", "robust_mad")
    if detector_method not in _VALID_DETECTORS:
        raise ApiError(
            400,
            "INVALID_PARAMETER",
            f"detector_method must be one of {_VALID_DETECTORS}.",
        )

    normalization_method = payload.get("normalization_method", "robust_mad_z")
    if normalization_method not in _VALID_NORMS:
        raise ApiError(
            400,
            "INVALID_PARAMETER",
            f"normalization_method must be one of {_VALID_NORMS}.",
        )

    temporal_gap = payload.get("temporal_gap", 5)
    if not isinstance(temporal_gap, int) or isinstance(temporal_gap, bool) or temporal_gap < 0:
        raise ApiError(400, "INVALID_PARAMETER", "temporal_gap must be an integer >= 0.")

    enable_anomalies = payload.get("enable_anomalies", True)
    if not isinstance(enable_anomalies, bool):
        raise ApiError(400, "INVALID_PARAMETER", "enable_anomalies must be a boolean.")

    return AnalysisRequest(
        spacecraft_id=spacecraft_id.strip(),
        seed=seed,
        train_length=train_length,
        test_length=test_length,
        detector_method=detector_method,
        normalization_method=normalization_method,
        temporal_gap=temporal_gap,
        enable_anomalies=enable_anomalies,
    )


def parse_assistant_request(payload: Any) -> AssistantRequest:
    """Validate a bounded, plain-text assistant request."""
    if not isinstance(payload, dict):
        raise ApiError(400, "INVALID_JSON", "Request body must be a JSON object.")
    query = payload.get("query")
    if not isinstance(query, str) or not query.strip():
        raise ApiError(400, "INVALID_PARAMETER", "query must be a non-empty string.")
    query = query.strip()
    if len(query) > 1000:
        raise ApiError(400, "INVALID_PARAMETER", "query must be at most 1000 characters.")
    if any(ord(char) < 32 and char not in "\t\n\r" for char in query):
        raise ApiError(400, "INVALID_PARAMETER", "query contains unsupported control characters.")

    spacecraft_id = payload.get("spacecraft_id")
    if spacecraft_id is not None:
        if not isinstance(spacecraft_id, str) or not spacecraft_id.strip() or len(spacecraft_id) > 64:
            raise ApiError(400, "INVALID_PARAMETER", "spacecraft_id must be a non-empty string of at most 64 characters.")
        spacecraft_id = spacecraft_id.strip()
    return AssistantRequest(query=query, spacecraft_id=spacecraft_id)


def parse_ml_experiment_request(payload: Any) -> MLExperimentRequest:
    """Validate the bounded synthetic ML experiment request."""
    if not isinstance(payload, dict):
        raise ApiError(400, "INVALID_JSON", "Request body must be a JSON object.")
    seed = payload.get("seed", 42)
    if not isinstance(seed, int) or isinstance(seed, bool):
        raise ApiError(400, "INVALID_PARAMETER", "seed must be an integer.")
    return MLExperimentRequest(seed=seed)


def parse_satellite_registration_request(payload: Any) -> SatelliteRegistrationRequest:
    """Validate operator-supplied metadata without accepting telemetry values."""
    if not isinstance(payload, dict):
        raise ApiError(400, "INVALID_JSON", "Request body must be a JSON object.")
    try:
        raw_channels = payload.get("channels", [])
        if not isinstance(raw_channels, list):
            raise ValueError("channels must be an array")
        channels = tuple(
            SatelliteChannel(
                channel_id=channel.get("channel_id", channel.get("id")),
                name=channel.get("name", channel.get("channel_id", channel.get("id"))),
                subsystem=channel.get("subsystem"),
                unit=channel.get("unit"),
                sampling_interval_s=channel.get("sampling_interval_s"),
                description=channel.get("description"),
            )
            for channel in raw_channels
            if isinstance(channel, dict)
        )
        if len(channels) != len(raw_channels):
            raise ValueError("every channel must be an object")
        orbit = payload.get("orbit")
        if orbit is not None and not isinstance(orbit, dict):
            raise ValueError("orbit must be an object or null")
        profile = SatelliteProfile(
            spacecraft_id=payload.get("spacecraft_id", payload.get("id")),
            name=payload.get("name"),
            operator=payload.get("operator", ""),
            mission=payload.get("mission"),
            description=payload.get("description"),
            spacecraft_type=payload.get("spacecraft_type"),
            orbit=orbit,
            channels=channels,
        )
    except (TypeError, ValueError) as exc:
        raise ApiError(400, "INVALID_PARAMETER", str(exc)) from exc
    return SatelliteRegistrationRequest(profile=profile)


def to_json_compatible(obj: Any) -> Any:
    """Recursively convert dataclasses, Enums, and tuples into JSON-safe primitives."""
    if isinstance(obj, Enum):
        return obj.value
    if dataclasses.is_dataclass(obj) and not isinstance(obj, type):
        return {
            f.name: to_json_compatible(getattr(obj, f.name))
            for f in dataclasses.fields(obj)
        }
    if isinstance(obj, dict):
        return {
            (k.value if isinstance(k, Enum) else str(k)): to_json_compatible(v)
            for k, v in obj.items()
        }
    if isinstance(obj, (list, tuple)):
        return [to_json_compatible(item) for item in obj]
    return obj
