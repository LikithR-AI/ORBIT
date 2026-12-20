"""Operator-supplied satellite registry with an optional persistence boundary.

This registry intentionally stores metadata only. It does not ingest telemetry,
connect to spacecraft, or issue commands.
"""

from __future__ import annotations

from dataclasses import asdict
from threading import RLock
from typing import Any

from backend.satellites.models import SatelliteChannel, SatelliteProfile


class SatelliteRegistry:
    def __init__(self, database: Any | None = None) -> None:
        self._database = database
        self._profiles: dict[str, SatelliteProfile] = {}
        self._lock = RLock()
        if database is not None:
            for payload in database.list_satellites():
                profile = self._from_api(payload)
                self._profiles[profile.spacecraft_id] = profile

    def register(self, profile: SatelliteProfile) -> SatelliteProfile:
        with self._lock:
            if profile.spacecraft_id in self._profiles:
                raise ValueError(f"spacecraft_id '{profile.spacecraft_id}' is already registered")
            self._profiles[profile.spacecraft_id] = profile
            if self._database is not None:
                self._database.save_satellite(profile.spacecraft_id, self.to_api(profile))
        return profile

    def get(self, spacecraft_id: str) -> SatelliteProfile | None:
        with self._lock:
            return self._profiles.get(spacecraft_id)

    def list(self) -> tuple[SatelliteProfile, ...]:
        with self._lock:
            return tuple(self._profiles[key] for key in sorted(self._profiles))

    @staticmethod
    def to_api(profile: SatelliteProfile) -> dict[str, object]:
        payload = asdict(profile)
        payload["channels"] = [asdict(channel) for channel in profile.channels]
        return payload

    @staticmethod
    def _from_api(payload: dict[str, object]) -> SatelliteProfile:
        channels = tuple(
            SatelliteChannel(
                channel_id=str(channel["channel_id"]),
                name=str(channel["name"]),
                subsystem=channel.get("subsystem"),
                unit=channel.get("unit"),
                sampling_interval_s=channel.get("sampling_interval_s"),
                description=channel.get("description"),
            )
            for channel in payload.get("channels", [])
            if isinstance(channel, dict)
        )
        return SatelliteProfile(
            spacecraft_id=str(payload["spacecraft_id"]),
            name=str(payload["name"]),
            operator=str(payload["operator"]),
            mission=payload.get("mission"),
            description=payload.get("description"),
            spacecraft_type=payload.get("spacecraft_type"),
            orbit=payload.get("orbit"),
            channels=channels,
            provenance=str(payload.get("provenance", "operator_supplied")),
            analysis_available=bool(payload.get("analysis_available", False)),
        )
