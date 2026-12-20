"""Unit tests for ORBIT M11.2 Research Evaluation Engine (DEC-M4, DEC-M5)."""

from __future__ import annotations

import unittest

from backend.evaluation import (
    DiscreteInterval,
    EvaluationMode,
    compute_pr_diagnostics,
    evaluate_mode,
    match_events_exact,
)


class TestThreeStageExactMatching(unittest.TestCase):
    """Tests for DEC-M5 Three-Stage Exact Integer Event-Matching Protocol."""

    def test_stage1_max_cardinality_beats_greedy_max_intersection(self) -> None:
        # G0=[1,8], G1=[10,11]; P0=[1,3], P1=[1,11]
        # Greedy max-intersection picks (G0, P1) with inter=8, leaving G1 unmatched.
        # Stage 1 must instead choose (G0, P0) + (G1, P1), both eligible at IoU >= 0.1.
        gt = [DiscreteInterval(1, 8), DiscreteInterval(10, 11)]
        pred = [DiscreteInterval(1, 3), DiscreteInterval(1, 11)]
        res = match_events_exact(gt, pred, iou_threshold=0.1)
        self.assertEqual(res.m_star, 2)
        self.assertEqual(len(res.matched_pairs), 2)
        pairs = {(p.gt_interval.start, p.pred_interval.end) for p in res.matched_pairs}
        self.assertEqual(pairs, {(1, 3), (10, 11)})

    def test_stage2_max_intersection_breaks_cardinality_tie(self) -> None:
        # G0=[1,10], P0=[1,4] (inter=4), P1=[1,8] (inter=8). Both have card=1.
        # Stage 2 must pick P1 (inter=8 > 4).
        gt = [DiscreteInterval(1, 10)]
        pred = [DiscreteInterval(1, 4), DiscreteInterval(1, 8)]
        res = match_events_exact(gt, pred, iou_threshold=0.1)
        self.assertEqual(res.m_star, 1)
        self.assertEqual(res.o_star, 8)
        self.assertEqual(res.matched_pairs[0].pred_interval, DiscreteInterval(1, 8))

    def test_stage3_lexicographic_tie_breaking_and_determinism(self) -> None:
        # Symmetric tie: G0=[1,4], G1=[10,13], P0=[1,4], P1=[10,13] (plus cross-links impossible)
        # Better tie: G0=[1,10], P0=[1,5], P1=[6,10] -> both inter=5, IoU=0.5.
        # Stage 3 must deterministically pick P0 (smaller start, end).
        gt = [DiscreteInterval(1, 10)]
        pred = [DiscreteInterval(6, 10), DiscreteInterval(1, 5)]
        r1 = match_events_exact(gt, pred, iou_threshold=0.5)
        r2 = match_events_exact(gt, pred, iou_threshold=0.5)
        self.assertEqual(r1, r2)
        self.assertEqual(r1.m_star, 1)
        self.assertEqual(r1.o_star, 5)
        self.assertEqual(r1.matched_pairs[0].pred_interval, DiscreteInterval(1, 5))

    def test_exact_iou_boundary_and_empty_collections(self) -> None:
        # inter=1, union=10 -> IoU = 0.1 exactly (eligible at 0.1, ineligible at 0.3)
        gt = [DiscreteInterval(1, 10)]
        pred = [DiscreteInterval(1, 1)]
        self.assertEqual(match_events_exact(gt, pred, iou_threshold=0.1).m_star, 1)
        self.assertEqual(match_events_exact(gt, pred, iou_threshold=0.3).m_star, 0)

        self.assertEqual(match_events_exact([], pred, iou_threshold=0.1).m_star, 0)
        self.assertEqual(match_events_exact(gt, [], iou_threshold=0.1).m_star, 0)

    def test_interval_indices_are_integer_positive_and_ordered(self) -> None:
        invalid_intervals = (
            (1.5, 2, None),
            (True, 2, None),
            (1, False, None),
            (0, 1, None),
            (-1, 1, None),
            (3, 2, None),
            (1, 2, 1.5),
            (1, 2, True),
            (1, 2, 0),
        )
        for start, end, trigger in invalid_intervals:
            with self.subTest(start=start, end=end, trigger=trigger):
                with self.assertRaises(ValueError):
                    DiscreteInterval(start, end, trigger)

    def test_series_and_trigger_bounds_preserve_first_and_last_samples(self) -> None:
        with self.assertRaises(ValueError):
            evaluate_mode(EvaluationMode.CAUSAL, [], [], series_length=20.5)
        with self.assertRaises(ValueError):
            evaluate_mode(EvaluationMode.CAUSAL, [], [], series_length=True)
        with self.assertRaises(ValueError):
            evaluate_mode(
                EvaluationMode.CAUSAL,
                [DiscreteInterval(10, 12)],
                [DiscreteInterval(10, 12, t_trig=99)],
                series_length=20,
            )
        with self.assertRaises(ValueError):
            evaluate_mode(
                EvaluationMode.CAUSAL,
                [DiscreteInterval(10, 12)],
                [DiscreteInterval(10, 12, t_trig=9)],
                series_length=20,
            )

        report = evaluate_mode(
            EvaluationMode.CAUSAL,
            [DiscreteInterval(1, 1), DiscreteInterval(20, 20)],
            [DiscreteInterval(1, 1, 1), DiscreteInterval(20, 20, 20)],
            series_length=20,
        )
        self.assertEqual(report.delay_summary.delays, (0, 0))


class TestMetricsAndModes(unittest.TestCase):
    """Tests for DEC-M4 / DEC-M5 metrics, FA_rate, delay, and PR diagnostics."""

    def test_zero_denominator_na_policy(self) -> None:
        rep_no_pred = evaluate_mode(
            EvaluationMode.RAW,
            ground_truth=[DiscreteInterval(1, 5)],
            predictions=[],
            series_length=20,
        )
        m = rep_no_pred.metrics_by_threshold[0.1]
        self.assertEqual(m.precision_ev, "N/A")
        self.assertEqual(m.recall_ev, 0.0)
        self.assertEqual(m.f1_ev, "N/A")

        rep_no_gt = evaluate_mode(
            EvaluationMode.RAW,
            ground_truth=[],
            predictions=[DiscreteInterval(1, 5)],
            series_length=20,
        )
        m2 = rep_no_gt.metrics_by_threshold[0.1]
        self.assertEqual(m2.recall_ev, "N/A")
        self.assertEqual(m2.precision_ev, 0.0)
        self.assertEqual(m2.f1_ev, "N/A")

    def test_fa_rate_and_causal_vs_offline_delay(self) -> None:
        gt = [DiscreteInterval(10, 19)]  # len=10
        pred_causal = [
            DiscreteInterval(12, 19, t_trig=12),  # matched, delay=2
            DiscreteInterval(30, 32, t_trig=30),  # pure FA
        ]
        rep_causal = evaluate_mode(
            EvaluationMode.CAUSAL, gt, pred_causal, series_length=110
        )
        # N_norm = 110 - 10 = 100; E_pure = 1 -> FA_rate = (1/100)*10^4 = 100.0
        self.assertEqual(rep_causal.false_alarm_metrics.e_pure_count, 1)
        self.assertEqual(rep_causal.false_alarm_metrics.n_norm, 100)
        self.assertAlmostEqual(float(rep_causal.false_alarm_metrics.fa_rate), 100.0)
        self.assertEqual(rep_causal.delay_summary.delays, (2,))
        self.assertEqual(rep_causal.delay_summary.median_delay, 2.0)

        rep_offline = evaluate_mode(
            EvaluationMode.OFFLINE,
            gt,
            [DiscreteInterval(12, 19)],
            series_length=110,
        )
        self.assertEqual(rep_offline.delay_summary.delays, "N/A")
        self.assertEqual(rep_offline.delay_summary.median_delay, "N/A")

    def test_pr_diagnostics_deferred_until_estimators_are_defined(self) -> None:
        y_true = [0, 0, 1, 1, 0]
        scores = [0.1, 0.2, 0.9, 0.8, 0.3]
        diag = compute_pr_diagnostics(y_true, scores, max_buffer=1)
        self.assertEqual(diag.pr_auc, "N/A")
        self.assertEqual(diag.vus_pr, "N/A")
        self.assertIn("do not specify their estimators", diag.unavailable_reason or "")

    def test_raw_delay_is_not_mixed_with_causal_delay(self) -> None:
        report = evaluate_mode(
            EvaluationMode.RAW,
            [DiscreteInterval(10, 15)],
            [DiscreteInterval(12, 15, t_trig=12)],
            series_length=30,
        )
        self.assertEqual(report.delay_summary.delays, "N/A")

    def test_evaluator_rejects_uncoalesced_truth_and_out_of_bounds_intervals(self) -> None:
        with self.assertRaises(ValueError):
            evaluate_mode(
                EvaluationMode.CAUSAL,
                [DiscreteInterval(1, 3), DiscreteInterval(4, 5)],
                [],
                series_length=10,
            )

    def test_multiplicity_metrics_hand_calculated_with_multi_event_alert(self) -> None:
        ground_truth = [DiscreteInterval(10, 19), DiscreteInterval(30, 39)]
        predictions = [
            DiscreteInterval(10, 15),
            DiscreteInterval(16, 19),
            DiscreteInterval(30, 39),
            DiscreteInterval(35, 35),
            DiscreteInterval(19, 30),  # overlaps both events but is below IoU threshold
        ]
        report = evaluate_mode(EvaluationMode.RAW, ground_truth, predictions, 50)
        metrics = report.false_alarm_metrics

        # Both events are detected. Each has three overlapping alerts (S_det=6).
        # Five alerts hit at least one event; total any-hit incidences are six.
        self.assertEqual(metrics.detected_event_count, 2)
        self.assertEqual(metrics.detected_event_alert_incidence_count, 6)
        self.assertEqual(metrics.detected_events_with_multiple_alerts, 2)
        self.assertEqual(metrics.any_hit_alert_count, 5)
        self.assertEqual(metrics.any_hit_event_incidence_count, 6)
        self.assertEqual(metrics.fi, 3.0)
        self.assertEqual(metrics.fef, 1.0)
        self.assertAlmostEqual(metrics.eoir, 2 / 3)
        self.assertAlmostEqual(metrics.omi, 6 / 5)
        self.assertEqual(metrics.e_matched_count + metrics.e_ov_det_count + metrics.e_sub_count + metrics.e_pure_count, 5)

    def test_multiplicity_metrics_one_to_one_and_undefined_denominators(self) -> None:
        one_to_one = evaluate_mode(
            EvaluationMode.RAW,
            [DiscreteInterval(10, 19)],
            [DiscreteInterval(10, 19)],
            30,
        ).false_alarm_metrics
        self.assertEqual((one_to_one.fi, one_to_one.fef, one_to_one.eoir, one_to_one.omi), (1.0, 0.0, 0.0, 1.0))

        no_predictions = evaluate_mode(
            EvaluationMode.RAW, [DiscreteInterval(10, 19)], [], 30
        ).false_alarm_metrics
        self.assertEqual((no_predictions.fi, no_predictions.fef, no_predictions.eoir, no_predictions.omi), ("N/A", "N/A", "N/A", "N/A"))
        self.assertEqual(no_predictions.any_hit_event_incidence_count, 0)

        no_ground_truth = evaluate_mode(
            EvaluationMode.RAW, [], [DiscreteInterval(20, 21)], 30
        ).false_alarm_metrics
        self.assertEqual(no_ground_truth.e_pure_count, 1)
        self.assertEqual((no_ground_truth.fi, no_ground_truth.fef, no_ground_truth.eoir, no_ground_truth.omi), ("N/A", "N/A", "N/A", "N/A"))

        multiple_alerts = evaluate_mode(
            EvaluationMode.RAW,
            [DiscreteInterval(10, 19)],
            [DiscreteInterval(10, 14), DiscreteInterval(15, 19)],
            30,
        ).false_alarm_metrics
        self.assertEqual((multiple_alerts.fi, multiple_alerts.fef, multiple_alerts.eoir, multiple_alerts.omi), (2.0, 1.0, 0.5, 1.0))

        unmatched = evaluate_mode(
            EvaluationMode.RAW,
            [DiscreteInterval(10, 19)],
            [DiscreteInterval(25, 26)],
            30,
        ).false_alarm_metrics
        self.assertEqual(unmatched.e_pure_count, 1)
        self.assertEqual((unmatched.fi, unmatched.fef, unmatched.eoir, unmatched.omi), ("N/A", "N/A", "N/A", "N/A"))
        with self.assertRaises(ValueError):
            evaluate_mode(
                EvaluationMode.CAUSAL,
                [DiscreteInterval(1, 11)],
                [],
                series_length=10,
            )


if __name__ == "__main__":
    unittest.main()
