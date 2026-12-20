"""Unit tests for ORBIT M11.1 research data preparation (DEC-M2, DEC-M3, DEC-M6)."""

from __future__ import annotations

import math
import unittest

from backend.preprocessing import (
    build_causal_windows,
    build_lagged_command_features,
    coalesce_ground_truth_intervals,
    split_chronological,
)
from backend.synthetic import AnomalyScenarioType, GroundTruthInterval


class TestChronologicalSplitter(unittest.TestCase):
    """Tests for DEC-M3 chronological train-fit / purge / train-cal splitting."""

    def test_valid_split_boundaries_and_non_overlap(self) -> None:
        split = split_chronological(series_length=110, p_max=5, w_max=10)
        self.assertEqual(split.n_purge, 10)
        self.assertEqual(split.n_eff, 100)
        self.assertEqual(split.n_fit, 80)
        self.assertEqual(split.n_cal, 20)
        self.assertEqual((split.fit_start, split.fit_end), (1, 80))
        self.assertEqual((split.purge_start, split.purge_end), (81, 90))
        self.assertEqual((split.cal_start, split.cal_end), (91, 110))

        seq = list(range(1, 111))
        fit_slice, cal_slice = split.slice_sequence(seq)
        self.assertEqual(fit_slice, tuple(range(1, 81)))
        self.assertEqual(cal_slice, tuple(range(91, 111)))
        self.assertTrue(set(fit_slice).isdisjoint(set(cal_slice)))
        self.assertEqual(seq, list(range(1, 111)))  # Input immutability

    def test_invalid_or_infeasible_configurations_rejected(self) -> None:
        with self.assertRaises(ValueError):
            split_chronological(series_length=1, p_max=0, w_max=0)
        with self.assertRaises(ValueError):
            split_chronological(series_length=20, p_max=5, w_max=10, n_purge=5)
        with self.assertRaises(ValueError):
            split_chronological(series_length=11, p_max=0, w_max=10)  # n_eff = 1 < 2
        with self.assertRaises(ValueError):
            split_chronological(series_length=2, p_max=0, w_max=0, fit_ratio=0.1)

    def test_fractional_and_boolean_index_counts_are_rejected(self) -> None:
        invalid_calls = (
            lambda: split_chronological(series_length=10.5),
            lambda: split_chronological(series_length=True),
            lambda: split_chronological(series_length=10, p_max=1.5),
            lambda: split_chronological(series_length=10, p_max=True),
            lambda: split_chronological(series_length=10, w_max=1.5),
            lambda: split_chronological(series_length=10, w_max=False),
            lambda: split_chronological(series_length=10, n_purge=1.5),
            lambda: split_chronological(series_length=10, n_purge=True),
        )
        for invalid_call in invalid_calls:
            with self.subTest(call=invalid_call):
                with self.assertRaises(ValueError):
                    invalid_call()


class TestIntervalCoalescing(unittest.TestCase):
    """Tests for DEC-M2 deterministic ground-truth interval coalescing."""

    def test_overlapping_and_adjacent_intervals_coalesced_and_g_orig_preserved(self) -> None:
        ivs = [
            GroundTruthInterval("CH-1", 20, 25, AnomalyScenarioType.DRIFT, "medium"),
            GroundTruthInterval("CH-1", 5, 10, AnomalyScenarioType.POINT_SPIKE, "high"),
            GroundTruthInterval("CH-1", 11, 14, AnomalyScenarioType.STEP_SHIFT, "high"),
            GroundTruthInterval("CH-1", 8, 12, AnomalyScenarioType.DRIFT, "low"),
        ]
        res = coalesce_ground_truth_intervals(ivs)
        self.assertEqual(res.m_orig, 4)
        self.assertEqual(res.m, 2)
        self.assertEqual(res.g_orig, tuple(ivs))
        self.assertEqual((res.g_coalesced[0].start, res.g_coalesced[0].end), (5, 14))
        self.assertEqual(res.g_coalesced[0].source_count, 3)
        self.assertEqual((res.g_coalesced[1].start, res.g_coalesced[1].end), (20, 25))
        self.assertEqual(res.g_coalesced[1].source_count, 1)

    def test_empty_and_invalid_intervals(self) -> None:
        empty_res = coalesce_ground_truth_intervals([])
        self.assertEqual(empty_res.m_orig, 0)
        self.assertEqual(empty_res.m, 0)

        bad_iv = GroundTruthInterval.__new__(GroundTruthInterval)
        object.__setattr__(bad_iv, "channel_id", "CH-1")
        object.__setattr__(bad_iv, "start", 0)
        object.__setattr__(bad_iv, "end", 5)
        object.__setattr__(bad_iv, "scenario_type", AnomalyScenarioType.DRIFT)
        object.__setattr__(bad_iv, "severity", "low")
        with self.assertRaises(ValueError):
            coalesce_ground_truth_intervals([bad_iv])

        with self.assertRaises(ValueError):
            GroundTruthInterval("CH-1", 1.5, 3, AnomalyScenarioType.DRIFT, "low")
        with self.assertRaises(ValueError):
            GroundTruthInterval("CH-1", True, 3, AnomalyScenarioType.DRIFT, "low")

    def test_intervals_from_distinct_channels_cannot_be_coalesced_together(self) -> None:
        intervals = [
            GroundTruthInterval("CH-1", 2, 4, AnomalyScenarioType.DRIFT, "low"),
            GroundTruthInterval("CH-2", 3, 5, AnomalyScenarioType.DRIFT, "low"),
        ]
        with self.assertRaises(ValueError):
            coalesce_ground_truth_intervals(intervals)


class TestCausalWindowsAndLaggedCommands(unittest.TestCase):
    """Tests for DEC-M6 causal windowing and strictly lagged command features."""

    def test_causal_windows_strictly_historical_and_deterministic(self) -> None:
        telemetry = [10.0, 20.0, 30.0, 40.0, 50.0]
        w1 = build_causal_windows(telemetry, window_size=3)
        w2 = build_causal_windows(telemetry, window_size=3)
        self.assertEqual(w1, w2)
        self.assertEqual(len(w1), 3)
        self.assertEqual((w1[0].t, w1[0].start, w1[0].end, w1[0].values), (3, 1, 3, (10.0, 20.0, 30.0)))
        self.assertEqual((w1[2].t, w1[2].start, w1[2].end, w1[2].values), (5, 3, 5, (30.0, 40.0, 50.0)))

        with self.assertRaises(ValueError):
            build_causal_windows(telemetry, window_size=0)
        with self.assertRaises(ValueError):
            build_causal_windows(telemetry, window_size=6)
        with self.assertRaises(ValueError):
            build_causal_windows([1.0, math.nan], window_size=1)

        self.assertEqual(
            [(window.t, window.start, window.end) for window in build_causal_windows([1, 2], 1)],
            [(1, 1, 1), (2, 2, 2)],
        )
        with self.assertRaises(ValueError):
            build_causal_windows([], window_size=1)
        with self.assertRaises(ValueError):
            build_causal_windows([1.0], window_size=2)
        for invalid_size in (1.5, True, 0, -1):
            with self.subTest(window_size=invalid_size):
                with self.assertRaises(ValueError):
                    build_causal_windows([1.0, 2.0], window_size=invalid_size)

    def test_lagged_command_features_enforce_strict_lag_and_mode(self) -> None:
        telemetry = [1.0, 2.0, 3.0, 4.0, 5.0]
        commands = [(0,), (1,), (0,), (1,), (0,)]

        with self.assertRaises(ValueError):
            build_lagged_command_features(
                telemetry, commands=commands, telemetry_lag=1, command_lag=0, include_commands=True
            )
        with self.assertRaises(ValueError):
            build_lagged_command_features(
                telemetry,
                commands=[(0,), (0.5,), (0,), (1,), (0,)],
                include_commands=True,
            )

        for kwargs in (
            {"telemetry_lag": 1.5},
            {"telemetry_lag": True},
            {"telemetry_lag": 0},
            {"command_lag": 1.5},
            {"command_lag": True},
            {"command_lag": 0},
        ):
            with self.subTest(kwargs=kwargs):
                with self.assertRaises(ValueError):
                    build_lagged_command_features(telemetry, **kwargs)

        with self.assertRaises(ValueError):
            build_lagged_command_features([], telemetry_lag=1)
        with self.assertRaises(ValueError):
            build_lagged_command_features([1.0], telemetry_lag=1)

        t_only = build_lagged_command_features(telemetry, telemetry_lag=2, include_commands=False)
        self.assertEqual(t_only[0].mode, "telemetry_only")
        self.assertEqual(t_only[0].t, 3)
        self.assertEqual(t_only[0].telemetry_lags, (1.0, 2.0))
        self.assertEqual(t_only[0].command_lags, ())

        cmd_cond = build_lagged_command_features(
            telemetry, commands=commands, telemetry_lag=2, command_lag=2, include_commands=True
        )
        self.assertEqual(cmd_cond[0].mode, "command_conditioned")
        self.assertEqual(cmd_cond[0].t, 3)
        self.assertEqual(cmd_cond[0].telemetry_lags, (1.0, 2.0))
        self.assertEqual(cmd_cond[0].command_lags, ((0,), (1,)))  # Strictly t-2, t-1; never t=3


if __name__ == "__main__":
    unittest.main()
