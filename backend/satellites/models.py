"""Validated operator-supplied satellite metadata models."""

from __future__ import annotations

from dataclasses import dataclass, field
import math
import re


_ID_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_-]{1,63}$")


def _text(value: str | None, field_name: str, maximum: int, required: bool = False) -> str | None:
    if value is None:
        if required:
            raise ValueError(f"{field_name} is required")
        return None
    if not isinstance(value, str) or not value.strip() or len(value.strip()) > maximum:
        raise ValueError(f"{field_name} must be a non-empty string of at most {maximum} characters")
    return value.strip()


@dataclass(frozen=True)
class SatelliteChannel:
    channel_id: str
    name: str
    subsystem: str | None = None
    unit: str | None = None
    sampling_interval_s: float | None = None
    description: str | None = None

    def __post_init__(self) -> None:
        channel_id = _text(self.channel_id, "channel_id", 64, required=True)
        if not _ID_RE.fullmatch(channel_id or ""):
            raise ValueError("channel_id may contain only letters, numbers, '_' and '-'")
        object.__setattr__(self, "channel_id", channel_id)
        object.__setattr__(self, "name", _text(self.name, "name", 128, required=True))
        object.__setattr__(self, "subsystem", _text(self.subsystem, "subsystem", 64))
        object.__setattr__(self, "unit", _text(self.unit, "unit", 32))
        object.__setattr__(self, "description", _text(self.description, "description", 500))
        if self.sampling_interval_s is not None:
            interval = float(self.sampling_interval_s)
            if not math.isfinite(interval) or interval <= 0:
                raise ValueError("sampling_interval_s must be finite and > 0")
            object.__setattr__(self, "sampling_interval_s", interval)


@dataclass(frozen=True)
class SatelliteProfile:
    spacecraft_id: str
    name: str
    operator: str
    mission: str | None = None
    description: str | None = None
    spacecraft_type: str | None = None
    orbit: dict[str, float | str] | None = None
    channels: tuple[SatelliteChannel, ...] = field(default_factory=tuple)
    provenance: str = "operator_supplied"
    analysis_available: bool = False

    def __post_init__(self) -> None:
        spacecraft_id = _text(self.spacecraft_id, "spacecraft_id", 64, required=True)
        if not _ID_RE.fullmatch(spacecraft_id or ""):
            raise ValueError("spacecraft_id may contain only letters, numbers, '_' and '-'")
        object.__setattr__(self, "spacecraft_id", spacecraft_id)
        object.__setattr__(self, "name", _text(self.name, "name", 128, required=True))
        object.__setattr__(self, "operator", _text(self.operator, "operator", 128, required=True))
        object.__setattr__(self, "mission", _text(self.mission, "mission", 128))
        object.__setattr__(self, "description", _text(self.description, "description", 1000))
        object.__setattr__(self, "spacecraft_type", _text(self.spacecraft_type, "spacecraft_type", 128))
        channel_ids = [channel.channel_id for channel in self.channels]
        if len(channel_ids) != len(set(channel_ids)):
            raise ValueError("channel IDs must be unique per satellite")
        if self.orbit is not None:
            normalized: dict[str, float | str] = {}
            for key in ("altitude_km", "inclination_deg", "raan_deg", "phase_deg"):
                if key in self.orbit:
                    value = float(self.orbit[key])
                    if not math.isfinite(value) or value < 0:
                        raise ValueError(f"orbit.{key} must be finite and >= 0")
                    normalized[key] = value
            if "altitude_km" not in normalized or "inclination_deg" not in normalized:
                raise ValueError("orbit requires altitude_km and inclination_deg")
            normalized["provenance"] = str(self.orbit.get("provenance", "operator_supplied"))
            object.__setattr__(self, "orbit", normalized)
