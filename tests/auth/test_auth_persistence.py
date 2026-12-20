"""Focused authentication and SQLite persistence tests without network sockets."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from backend.api import OrbitApiService
from backend.api.schemas import parse_satellite_registration_request


class TestAuthAndPersistence(unittest.TestCase):
    def test_registration_login_and_revocation(self) -> None:
        service = OrbitApiService()
        created = service.register_user("operator.test", "SecurePass123")
        self.assertEqual(service.authenticate_token(created["token"])["username"], "operator.test")
        logged_in = service.login_user("operator.test", "SecurePass123")
        self.assertNotEqual(created["token"], logged_in["token"])
        service.logout_user(logged_in["token"])
        self.assertIsNone(service.authenticate_token(logged_in["token"]))
        with self.assertRaises(Exception):
            service.login_user("operator.test", "wrong-password")

    def test_satellite_metadata_survives_database_reopen(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "orbit.sqlite3"
            first = OrbitApiService(str(path))
            first.register_spacecraft(
                parse_satellite_registration_request(
                    {
                        "spacecraft_id": "PERSIST-DEMO-01",
                        "name": "Persistent demo satellite",
                        "operator": "ORBIT demo",
                        "orbit": {"altitude_km": 600, "inclination_deg": 97.8},
                        "channels": [{"channel_id": "BUS-V", "name": "Bus voltage"}],
                    }
                )
            )
            second = OrbitApiService(str(path))
            self.assertEqual(second.get_spacecraft("PERSIST-DEMO-01")["name"], "Persistent demo satellite")


if __name__ == "__main__":
    unittest.main()
