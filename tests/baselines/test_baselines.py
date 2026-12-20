"""Tests for DEC-M3 calibration and DEC-M7 baseline score implementations."""

from __future__ import annotations

import math
import unittest

from backend.baselines import (
    BaselineConfig,
    BaselineName,
    calibrate_mad_z,
    calibrate_quantile,
    score_baseline,
)


class TestThresholdCalibration(unittest.TestCase):
    def test_quantile_support_boundary_and_order_statistic(self) -> None:
        unsupported = calibrate_quantile(range(199), alpha=0.005)
        self.assertFalse(unsupported.supported)
        self.assertIsNone(unsupported.threshold)
        self.assertEqual(unsupported.score_count, 199)

        supported = calibrate_quantile(range(200), alpha=0.005)
        self.assertTrue(supported.supported)
        self.assertEqual(supported.threshold, 198.0)
        self.assertEqual(supported.estimator, "type-1 inverse empirical CDF (order statistic)")

    def test_calibration_rejects_invalid_scores_and_alpha(self) -> None:
        with self.assertRaises(ValueError):
            calibrate_quantile([1.0], alpha=0.02)
        with self.assertRaises(ValueError):
            calibrate_mad_z([1.0, math.nan])

    def test_mad_z_reports_degenerate_calibration(self) -> None:
        result = calibrate_mad_z([4.0, 4.0, 4.0])
        self.assertTrue(result.supported)
        self.assertEqual(result.threshold, 4.0)
        self.assertIn("MAD is zero", result.warning or "")


class TestBaselineScores(unittest.TestCase):
    def setUp(self) -> None:
        self.values = tuple(
            2.0 + math.sin(index / 4.0) + 0.03 * math.sin(index * 2.17)
            for index in range(160)
        )
        self.commands = tuple((int((index // 5) % 2),) for index in range(len(self.values)))

    def test_stochastic_and_constant_baselines_are_reproducible(self) -> None:
        cfg = BaselineConfig(BaselineName.UNIFORM_RANDOM, seed=13)
        self.assertEqual(
            score_baseline(cfg, self.values, 100),
            score_baseline(cfg, self.values, 100),
        )
        const = score_baseline(BaselineConfig(BaselineName.CONSTANT_POSITIVE), self.values, 100)
        self.assertEqual(const.scores, (1.0,) * len(self.values))

    def test_mad_and_diff_baselines(self) -> None:
        global_mad = score_baseline(BaselineConfig(BaselineName.GLOBAL_MAD), self.values, 100)
        rolling = score_baseline(
            BaselineConfig(BaselineName.ROLLING_MAD, window_size=8), self.values, 100
        )
        diff = score_baseline(BaselineConfig(BaselineName.DIFF1), self.values, 100)
        self.assertTrue(all(score is not None for score in global_mad.scores))
        self.assertIsNone(rolling.scores[7])
        self.assertIsNotNone(rolling.scores[8])
        self.assertIsNone(diff.scores[0])
        self.assertEqual(diff.scores[1], abs(self.values[1] - self.values[0]))

    def test_ridge_arx_uses_only_strictly_lagged_commands(self) -> None:
        config = BaselineConfig(BaselineName.RIDGE_ARX, lag=4)
        baseline = score_baseline(config, self.values, 100, self.commands)
        changed_current = list(self.commands)
        changed_current[120] = (1 - changed_current[120][0],)
        changed_future = list(self.commands)
        changed_future[121] = (1 - changed_future[121][0],)
        same_target_score = score_baseline(config, self.values, 100, changed_current)
        next_target_score = score_baseline(config, self.values, 100, changed_future)
        self.assertEqual(baseline.scores[120], same_target_score.scores[120])
        self.assertEqual(baseline.scores[120], next_target_score.scores[120])
        self.assertEqual(baseline.parameters["command_lag"], 1)

    def test_isolation_forest_is_causal_and_deterministic(self) -> None:
        config = BaselineConfig(
            BaselineName.ISOLATION_FOREST,
            seed=23,
            window_size=6,
            n_trees=12,
            max_samples=32,
        )
        first = score_baseline(config, self.values, 100)
        second = score_baseline(config, self.values, 100)
        self.assertEqual(first, second)
        self.assertTrue(all(score is None for score in first.scores[:5]))
        self.assertTrue(all(score is not None for score in first.scores[5:]))
        self.assertTrue(all(0.0 <= float(score) <= 1.0 for score in first.scores[5:]))

    def test_short_invalid_and_non_finite_inputs_fail_explicitly(self) -> None:
        with self.assertRaises(ValueError):
            score_baseline(BaselineConfig(BaselineName.RIDGE_AR, lag=5), [1.0] * 4, 4)
        with self.assertRaises(ValueError):
            score_baseline(BaselineConfig(BaselineName.GLOBAL_MAD), [1.0, math.inf], 1)
        with self.assertRaises(ValueError):
            score_baseline(
                BaselineConfig(BaselineName.RIDGE_ARX), self.values, 100,
                [(0,), (2,)] + list(self.commands[2:]),
            )
        with self.assertRaises(ValueError):
            score_baseline(
                BaselineConfig(BaselineName.ISOLATION_FOREST, window_size=20), self.values, 10
            )

    def test_integer_lags_windows_and_fit_counts_are_required(self) -> None:
        invalid_configs = (
            {"lag": 1.5},
            {"lag": True},
            {"window_size": 1.5},
            {"window_size": False},
            {"n_trees": 1.5},
            {"max_samples": True},
        )
        for kwargs in invalid_configs:
            with self.subTest(kwargs=kwargs):
                with self.assertRaises(ValueError):
                    BaselineConfig(BaselineName.RIDGE_AR, **kwargs)
        for n_fit in (10.5, True, 0, -1):
            with self.subTest(n_fit=n_fit):
                with self.assertRaises(ValueError):
                    score_baseline(BaselineConfig(BaselineName.UNIFORM_RANDOM), self.values, n_fit)


if __name__ == "__main__":
    unittest.main()
