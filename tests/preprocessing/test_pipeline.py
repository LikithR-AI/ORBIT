"""Unit tests for ORBIT Telemetry Validation and Preprocessing."""

from __future__ import annotations

import dataclasses
import math
import unittest

from backend.preprocessing import PreprocessingPipeline, TelemetryValidator
from backend.synthetic import (
    ChannelDataset,
    GroundTruthInterval,
    AnomalyScenarioType,
    Subsystem,
    SyntheticDataset,
    SyntheticTelemetryEngine,
    default_spacecraft_config,
)


class TestTelemetryValidationAndPreprocessing(unittest.TestCase):
    """Tests covering validation, train-only normalization, warnings, and provenance."""

    def setUp(self) -> None:
        self.engine = SyntheticTelemetryEngine()
        self.validator = TelemetryValidator()
        self.pipeline = PreprocessingPipeline(self.validator)
        self.valid_ds = self.engine.generate(default_spacecraft_config(seed=42))

    def test_valid_dataset_passes_validation_and_computes_stats(self) -> None:
        report = self.validator.validate(self.valid_ds)
        self.assertTrue(report.is_valid)
        self.assertEqual(len(report.errors), 0)
        for ch_id, res in report.channel_results.items():
            self.assertTrue(res.is_valid, msg=ch_id)
            self.assertTrue(res.usable, msg=ch_id)
            self.assertIsNotNone(res.train_stats)
            self.assertIsNotNone(res.test_stats)

    def test_none_nan_inf_rejected_and_blocked_from_normalization(self) -> None:
        for bad_val in (None, float("nan"), float("inf"), float("-inf")):
            ch = self.valid_ds.channels["EPS-BUS-V"]
            corrupted_train = (bad_val,) + ch.train_telemetry[1:]  # type: ignore[assignment]
            bad_ch = dataclasses.replace(ch, train_telemetry=corrupted_train)
            bad_ds = dataclasses.replace(
                self.valid_ds,
                channels={**self.valid_ds.channels, "EPS-BUS-V": bad_ch},
            )
            report = self.validator.validate(bad_ds)
            self.assertFalse(report.is_valid)
            self.assertFalse(report.channel_results["EPS-BUS-V"].usable)
            self.assertEqual(report.channel_results["EPS-BUS-V"].train_invalid_count, 1)
            with self.assertRaises(ValueError):
                self.pipeline.fit_transform(bad_ds)

    def test_invalid_command_and_sampling_interval_and_bounds_detected(self) -> None:
        ch = self.valid_ds.channels["TCS-PANEL-T"]
        bad_cmds = ((2,),) + ch.test_commands[1:]
        bad_gt = (
            GroundTruthInterval(
                channel_id="TCS-PANEL-T",
                start=1,
                end=len(ch.test_telemetry) + 5,
                scenario_type=AnomalyScenarioType.DRIFT,
                severity="medium",
            ),
        )
        bad_ch = dataclasses.replace(
            ch,
            sampling_interval_s=-1.0,
            test_commands=bad_cmds,
            ground_truth_intervals=bad_gt,
        )
        bad_ds = dataclasses.replace(
            self.valid_ds,
            channels={**self.valid_ds.channels, "TCS-PANEL-T": bad_ch},
        )
        report = self.validator.validate(bad_ds)
        self.assertFalse(report.is_valid)
        res = report.channel_results["TCS-PANEL-T"]
        self.assertEqual(res.command_invalid_count, 1)
        self.assertTrue(any("sampling_interval_s" in e for e in res.errors))
        self.assertTrue(any("out of bounds" in e for e in res.errors))

    def test_train_only_normalization_ignores_test_telemetry_and_labels(self) -> None:
        prep1 = self.pipeline.fit_transform(self.valid_ds, method="robust_mad_z")

        # Perturb test_telemetry heavily and remove ground_truth_intervals
        ch = self.valid_ds.channels["EPS-BUS-V"]
        perturbed_test = tuple(v + 500.0 for v in ch.test_telemetry)
        ch_perturbed = dataclasses.replace(
            ch,
            test_telemetry=perturbed_test,
            ground_truth_intervals=(),
        )
        ds_perturbed = dataclasses.replace(
            self.valid_ds,
            channels={**self.valid_ds.channels, "EPS-BUS-V": ch_perturbed},
        )
        prep2 = self.pipeline.fit_transform(ds_perturbed, method="robust_mad_z")

        self.assertEqual(
            prep1.channels["EPS-BUS-V"].normalization_params,
            prep2.channels["EPS-BUS-V"].normalization_params,
        )

    def test_zero_scale_fallback_records_explicit_warning(self) -> None:
        const_ch = ChannelDataset(
            channel_id="CONST-CH",
            subsystem=Subsystem.EPS,
            unit="V",
            sampling_interval_s=1.0,
            train_telemetry=(5.0,) * 20,
            train_commands=((0,),) * 20,
            test_telemetry=(5.0,) * 10,
            test_commands=((0,),) * 10,
            ground_truth_intervals=(),
        )
        ds = SyntheticDataset(
            provenance=self.valid_ds.provenance,
            channels={"CONST-CH": const_ch},
        )
        prep = self.pipeline.fit_transform(ds, method="zscore")
        ch_out = prep.channels["CONST-CH"]
        self.assertTrue(ch_out.normalization_params.zero_scale_fallback)
        self.assertEqual(ch_out.normalization_params.scale, 1.0)
        self.assertTrue(any("Zero-scale fallback" in w for w in ch_out.warnings))
        self.assertTrue(any("zero_scale_fallback" in entry for entry in prep.transformation_log))

    def test_preserves_provenance_and_input_immutability(self) -> None:
        snapshot = dataclasses.asdict(self.valid_ds)
        prep = self.pipeline.fit_transform(self.valid_ds, method="robust_mad_z")
        self.assertEqual(prep.provenance, self.valid_ds.provenance)
        self.assertTrue(prep.provenance.is_synthetic)
        self.assertFalse(prep.provenance.nasa_smap_msl_compatible)
        self.assertEqual(snapshot, dataclasses.asdict(self.valid_ds))


if __name__ == "__main__":
    unittest.main()
