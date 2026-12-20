"""Tests for operator-supplied satellite registration."""

from __future__ import annotations

import unittest

from backend.api import OrbitApiService
from backend.api.schemas import parse_satellite_registration_request


class TestSatelliteRegistry(unittest.TestCase):
    def _request(self, spacecraft_id: str = "ISRO-DEMO-01"):
        return parse_satellite_registration_request(
            {
                "spacecraft_id": spacecraft_id,
                "name": "ISRO Demonstrator",
                "operator": "ISRO",
                "mission": "Operator supplied mission",
                "spacecraft_type": "Earth observation",
                "orbit": {"altitude_km": 600, "inclination_deg": 97.8},
                "channels": [
                    {"channel_id": "BUS-V", "name": "Bus voltage", "subsystem": "EPS", "unit": "V"}
                ],
            }
        )

    def test_registration_is_visible_but_metadata_only(self) -> None:
        service = OrbitApiService()
        registered = service.register_spacecraft(self._request())
        self.assertEqual(registered["registration_status"], "REGISTERED_METADATA_ONLY")
        spacecraft = service.get_spacecraft("ISRO-DEMO-01")
        self.assertEqual(spacecraft["operator"], "ISRO")
        self.assertFalse(spacecraft["analysis_available"])
        channels = service.get_workspace_channels("ISRO-DEMO-01")
        self.assertFalse(channels["telemetry_connected"])
        self.assertEqual(channels["channels"][0]["id"], "BUS-V")
        self.assertEqual(service.get_workspace_health("ISRO-DEMO-01")["health"]["overall"]["status"], "UNKNOWN")

    def test_duplicate_and_reserved_ids_are_rejected(self) -> None:
        service = OrbitApiService()
        service.register_spacecraft(self._request())
        with self.assertRaises(Exception):
            service.register_spacecraft(self._request())
        with self.assertRaises(Exception):
            service.register_spacecraft(self._request("ORBIT-SYNTH-01"))

    def test_invalid_orbit_and_channel_metadata_are_rejected(self) -> None:
        with self.assertRaises(Exception):
            parse_satellite_registration_request(
                {"spacecraft_id": "BAD", "name": "Bad", "operator": "ISRO", "orbit": {"altitude_km": 600}}
            )
        with self.assertRaises(Exception):
            parse_satellite_registration_request(
                {"spacecraft_id": "BAD", "name": "Bad", "operator": "ISRO", "channels": [{"channel_id": "BUS"}, {"channel_id": "BUS"}]}
            )


if __name__ == "__main__":
    unittest.main()
