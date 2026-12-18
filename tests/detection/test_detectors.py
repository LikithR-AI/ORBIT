"""Unit tests for ORBIT Anomaly Detection Engine."""

from __future__ import annotations

import dataclasses
import unittest

from backend.detection import (
    CausalChangeDetector,
    DetectorConfig,
    RobustMadDetector,
    StatisticalThresholdDetector,
)
from backend.preprocessing import PreprocessingPipeline
from backend.synthetic import (
    ChannelConfig,
    SpacecraftConfig,
    Subsystem,
    SyntheticTelemetryEngine,
    default_spacecraft_config,
)


class TestAnomalyDetectors(unittest.TestCase):
    """Tests for StatisticalThresholdDetector, RobustMadDetector, and CausalChangeDetector."""

    def setUp(self) -> None:
        self.engine = SyntheticTelemetryEngine()
        self.pipeline = PreprocessingPipeline()
        self.anom_ds = self.pipeline.fit_transform(
            self.engine.generate(default_spacecraft_config(seed=42)),
            method="robust_mad_z",
        )
        nominal_cfg = dataclasses.replace(default_spacecraft_config(seed=42), anomalies=())
        self.nominal_ds = self.pipeline.fit_transform(
            self.engine.generate(nominal_cfg),
            method="robust_mad_z",
        )

    def test_nominal_telemetry_produces_no_false_positives_at_default_thresholds(self) -> None:
        for detector in (
            StatisticalThresholdDetector(),
            RobustMadDetector(),
            CausalChangeDetector(),
        ):
            report = detector.detect(self.nominal_ds)
            self.assertEqual(len(report.detections), 0, msg=detector.method_name)

    def test_injected_anomalies_detected_with_valid_bounds_and_provenance(self) -> None:
        for detector in (
            StatisticalThresholdDetector(),
            RobustMadDetector(),
            CausalChangeDetector(),
        ):
            report = detector.detect(self.anom_ds)
            self.assertTrue(report.provenance.is_synthetic)
            self.assertFalse(report.provenance.nasa_smap_msl_compatible)
            self.assertGreater(len(report.detections), 0, msg=detector.method_name)
            for det in report.detections:
                ch_len = len(self.anom_ds.channels[det.channel_id].test_normalized)
                self.assertGreaterEqual(det.start, 1)
                self.assertLessEqual(det.end, ch_len)
                self.assertGreaterEqual(det.end, det.start)
                self.assertTrue(det.evidence["causal"])

    def test_threshold_configurability_affects_sensitivity(self) -> None:
        low_cfg = DetectorConfig(z_threshold=2.0, mad_threshold=2.0, change_threshold=2.0)
        high_cfg = DetectorConfig(z_threshold=50.0, mad_threshold=50.0, change_threshold=50.0)

        for cls in (StatisticalThresholdDetector, RobustMadDetector, CausalChangeDetector):
            low_rep = cls(low_cfg).detect(self.anom_ds)
            high_rep = cls(high_cfg).detect(self.anom_ds)
            self.assertGreater(len(low_rep.detections), len(high_rep.detections))

    def test_boundary_conditions_constant_short_and_empty_inputs(self) -> None:
        # Constant channel (zero variance & zero MAD) + short test series (len=3 < window_size=20)
        short_cfg = SpacecraftConfig(
            seed=7,
            channels=(
                ChannelConfig(
                    channel_id="SHORT-CONST",
                    subsystem=Subsystem.EPS,
                    unit="V",
                    train_length=5,
                    test_length=3,
                    baseline_amplitude=0.0,
                    noise_std=0.0,
                    num_command_cols=0,
                ),
            ),
            anomalies=(),
        )
        short_ds = self.pipeline.fit_transform(self.engine.generate(short_cfg), method="zscore")
        for detector in (
            StatisticalThresholdDetector(),
            RobustMadDetector(),
            CausalChangeDetector(),
        ):
            rep = detector.detect(short_ds)
            self.assertEqual(len(rep.detections), 0)

        # Empty test_normalized boundary
        empty_ch = dataclasses.replace(short_ds.channels["SHORT-CONST"], test_normalized=())
        empty_ds = dataclasses.replace(short_ds, channels={"SHORT-CONST": empty_ch})
        for detector in (
            StatisticalThresholdDetector(),
            RobustMadDetector(),
            CausalChangeDetector(),
        ):
            rep = detector.detect(empty_ds)
            self.assertEqual(len(rep.detections), 0)

    def test_determinism_and_ground_truth_isolation(self) -> None:
        # Strip ground_truth_intervals completely; detector output must be identical
        stripped_channels = {
            k: dataclasses.replace(v, ground_truth_intervals=())
            for k, v in self.anom_ds.channels.items()
        }
        stripped_ds = dataclasses.replace(self.anom_ds, channels=stripped_channels)

        for detector in (
            StatisticalThresholdDetector(),
            RobustMadDetector(),
            CausalChangeDetector(),
        ):
            rep1 = detector.detect(self.anom_ds)
            rep2 = detector.detect(self.anom_ds)
            rep_stripped = detector.detect(stripped_ds)
            self.assertEqual(rep1, rep2)
            self.assertEqual(rep1, rep_stripped)


if __name__ == "__main__":
    unittest.main()
