"""Tests for the dependency-free neural MVP and full experiment runner."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from backend.ml.autoencoder import AutoencoderConfig, TemporalAutoencoder
from backend.ml.experiment import FULL_STACK_ALGORITHMS, run_full_synthetic_experiment, write_experiment_artifacts


class TestTemporalAutoencoder(unittest.TestCase):
    def test_training_and_scoring_are_deterministic_and_causal(self) -> None:
        values = [0.2 * (index % 5) for index in range(80)]
        config = AutoencoderConfig(window_size=8, hidden_size=4, epochs=8, seed=7)
        first = TemporalAutoencoder(config).fit(values[:60]).score(values)
        second = TemporalAutoencoder(config).fit(values[:60]).score(values)
        self.assertEqual(first, second)
        self.assertEqual(len(first.scores), len(values))
        self.assertEqual(first.scores[:7], (None,) * 7)
        self.assertGreaterEqual(first.train_loss, 0.0)

    def test_rejects_short_or_non_finite_values(self) -> None:
        model = TemporalAutoencoder(AutoencoderConfig(window_size=8))
        with self.assertRaises(ValueError):
            model.fit([1.0] * 7)
        with self.assertRaises(ValueError):
            model.fit([1.0, float("nan")] + [1.0] * 10)


class TestFullExperiment(unittest.TestCase):
    def test_full_experiment_reports_all_algorithms_and_is_synthetic(self) -> None:
        report = run_full_synthetic_experiment(seed=3)
        self.assertTrue(report["is_synthetic"])
        self.assertEqual(report["status"], "COMPLETED_SYNTHETIC_ONLY")
        self.assertEqual([row["algorithm"] for row in report["algorithms"]], list(FULL_STACK_ALGORITHMS))
        self.assertEqual(
            len(report["per_channel"]),
            len(report["split_manifest"]) * len(FULL_STACK_ALGORITHMS),
        )
        self.assertTrue(all("f1_percent" in row for row in report["algorithms"]))
        self.assertTrue(all("ground_truth_intervals" not in row for row in report["per_channel"]))
        summary = {row["algorithm"]: row for row in report["algorithms"]}
        self.assertGreater(summary["D1_temporal_dense_autoencoder"]["f1_percent"], 0.0)
        self.assertGreater(summary["D2_orbit_neural_classifier"]["f1_percent"], 0.0)

    def test_artifact_writer_creates_json_and_markdown(self) -> None:
        report = run_full_synthetic_experiment(seed=4)
        with tempfile.TemporaryDirectory() as directory:
            json_path, markdown_path = write_experiment_artifacts(report, directory)
            self.assertTrue(Path(json_path).exists())
            self.assertTrue(Path(markdown_path).exists())
            self.assertIn("SYNTHETIC_MVP", Path(markdown_path).read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
