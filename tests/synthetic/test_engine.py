"""Unit tests for the ORBIT Synthetic Spacecraft Telemetry Engine."""

from __future__ import annotations

import math
import unittest

from backend.synthetic import (
    AnomalyScenario,
    AnomalyScenarioType,
    ChannelConfig,
    SpacecraftConfig,
    Subsystem,
    SyntheticTelemetryEngine,
    default_spacecraft_config,
)


class TestSyntheticTelemetryEngine(unittest.TestCase):
    """Focused tests covering determinism, schema, provenance, and anomaly scenarios."""

    def setUp(self) -> None:
        self.engine = SyntheticTelemetryEngine()

    def test_determinism_same_seed_identical_output(self) -> None:
        cfg = default_spacecraft_config(seed=123)
        ds1 = self.engine.generate(cfg)
        ds2 = self.engine.generate(cfg)

        self.assertEqual(ds1.provenance, ds2.provenance)
        self.assertEqual(ds1.channels.keys(), ds2.channels.keys())
        for ch_id in ds1.channels:
            self.assertEqual(ds1.channels[ch_id], ds2.channels[ch_id])

    def test_different_seed_produces_distinct_telemetry(self) -> None:
        ds1 = self.engine.generate(default_spacecraft_config(seed=1))
        ds2 = self.engine.generate(default_spacecraft_config(seed=2))
        self.assertNotEqual(
            ds1.channels["EPS-BUS-V"].train_telemetry,
            ds2.channels["EPS-BUS-V"].train_telemetry,
        )

    def test_provenance_marks_synthetic_and_non_nasa(self) -> None:
        ds = self.engine.generate(default_spacecraft_config(seed=42))
        self.assertTrue(ds.provenance.is_synthetic)
        self.assertEqual(ds.provenance.data_source_label, "SYNTHETIC_MVP")
        self.assertFalse(ds.provenance.nasa_smap_msl_compatible)
        self.assertEqual(ds.provenance.seed, 42)

    def test_subsystems_finite_values_and_command_integrity(self) -> None:
        ds = self.engine.generate(default_spacecraft_config(seed=42))
        subsystems = {ch.subsystem for ch in ds.channels.values()}
        self.assertEqual(
            subsystems,
            {Subsystem.EPS, Subsystem.TCS, Subsystem.ADCS, Subsystem.COMMS},
        )

        for ch in ds.channels.values():
            self.assertTrue(all(math.isfinite(v) for v in ch.train_telemetry))
            self.assertTrue(all(math.isfinite(v) for v in ch.test_telemetry))
            for row in ch.train_commands + ch.test_commands:
                self.assertTrue(all(c in (0, 1) for c in row))
            for gt in ch.ground_truth_intervals:
                self.assertGreaterEqual(gt.start, 1)
                self.assertLessEqual(gt.end, len(ch.test_telemetry))
                self.assertGreaterEqual(gt.length, 1)

    def test_all_four_anomaly_scenarios_injected_and_labeled(self) -> None:
        cfg = default_spacecraft_config(seed=42)
        ds = self.engine.generate(cfg)

        recorded_types = {
            gt.scenario_type
            for ch in ds.channels.values()
            for gt in ch.ground_truth_intervals
        }
        self.assertEqual(
            recorded_types,
            {
                AnomalyScenarioType.POINT_SPIKE,
                AnomalyScenarioType.STEP_SHIFT,
                AnomalyScenarioType.DRIFT,
                AnomalyScenarioType.CONTEXTUAL_COMMAND_MISMATCH,
            },
        )

        # Verify point_spike magnitude at midpoint of ADCS-GYRO-X [50, 52] -> index 51 (0-based 50)
        adcs = ds.channels["ADCS-GYRO-X"]
        self.assertGreater(adcs.test_telemetry[50], 1.5)

    def test_out_of_bounds_anomaly_raises_value_error(self) -> None:
        cfg = SpacecraftConfig(
            seed=42,
            channels=(
                ChannelConfig(
                    channel_id="EPS-BUS-V",
                    subsystem=Subsystem.EPS,
                    unit="V",
                    train_length=50,
                    test_length=50,
                ),
            ),
            anomalies=(
                AnomalyScenario(
                    channel_id="EPS-BUS-V",
                    scenario_type=AnomalyScenarioType.STEP_SHIFT,
                    start=40,
                    end=60,
                    magnitude=1.0,
                ),
            ),
        )
        with self.assertRaises(ValueError):
            self.engine.generate(cfg)

    def test_synthetic_sequence_lengths_and_anomaly_indices_are_integers(self) -> None:
        with self.assertRaises(ValueError):
            ChannelConfig("CH", Subsystem.EPS, "V", 10.5, 5)
        with self.assertRaises(ValueError):
            ChannelConfig("CH", Subsystem.EPS, "V", True, 5)
        with self.assertRaises(ValueError):
            AnomalyScenario("CH", AnomalyScenarioType.POINT_SPIKE, 1.5, 2, 1.0)


if __name__ == "__main__":
    unittest.main()
