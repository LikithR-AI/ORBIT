"""Tests for the six-spacecraft synthetic configuration registry."""

from __future__ import annotations

import unittest

from backend.spacecraft import synthetic_fleet_configs


class TestSyntheticFleet(unittest.TestCase):
    def test_six_unique_reproducible_profiles_have_distinct_operating_configs(self) -> None:
        fleet = synthetic_fleet_configs(seed=42)
        repeated = synthetic_fleet_configs(seed=42)
        self.assertEqual(fleet, repeated)
        self.assertEqual(len(fleet), 6)
        self.assertEqual(len({entry.spacecraft_id for entry in fleet}), 6)
        self.assertEqual(fleet[0].spacecraft_id, "ORBIT-SYNTH-01")
        self.assertEqual(len({entry.profile_label for entry in fleet}), 6)
        self.assertNotEqual(fleet[0].config.channels, fleet[1].config.channels)
        self.assertEqual(fleet[-1].config.anomalies, ())
        self.assertTrue(all(entry.config.seed >= 42 for entry in fleet))

    def test_profiles_remain_explicitly_configured_not_empirical(self) -> None:
        fleet = synthetic_fleet_configs()
        for entry in fleet:
            self.assertTrue(entry.spacecraft_id.startswith("ORBIT-SYNTH-"))
            self.assertTrue(entry.config.channels)
            self.assertTrue(all(anomaly.end <= 200 for anomaly in entry.config.anomalies))


if __name__ == "__main__":
    unittest.main()
