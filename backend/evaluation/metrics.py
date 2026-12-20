"""Event metrics, FA_rate, causal delay, and PR diagnostics (DEC-M4, DEC-M5)."""

from __future__ import annotations

import math
import statistics
from typing import Literal, Sequence

from backend.indices import require_discrete_integer
from backend.evaluation.matching import interval_intersection, match_events_exact
from backend.evaluation.models import (
    DelaySummary,
    DiscreteInterval,
    EvaluationMode,
    EventMetrics,
    FalseAlarmMetrics,
    MatchingResult,
    ModeEvaluationReport,
    PRDiagnostics,
)


def compute_event_metrics(
    ground_truth: Sequence[DiscreteInterval],
    predictions: Sequence[DiscreteInterval],
    matching: MatchingResult,
) -> EventMetrics:
    """Compute event-level TP/FP/FN, Precision, Recall, F1, and Coverage (DEC-M5)."""
    m_gt = len(ground_truth)
    k_pred = len(predictions)
    tp_ev = len(matching.matched_pairs)
    fp_ev = len(matching.unmatched_pred_indices)
    fn_ev = len(matching.unmatched_gt_indices)

    precision_ev: float | Literal["N/A"] = tp_ev / k_pred if k_pred > 0 else "N/A"
    recall_ev: float | Literal["N/A"] = tp_ev / m_gt if m_gt > 0 else "N/A"

    if precision_ev == "N/A" or recall_ev == "N/A":
        f1_ev: float | Literal["N/A"] = "N/A"
    elif precision_ev == 0.0 and recall_ev == 0.0:
        f1_ev = 0.0
    else:
        f1_ev = 2.0 * precision_ev * recall_ev / (precision_ev + recall_ev)

    if m_gt == 0:
        event_coverage: float | Literal["N/A"] = "N/A"
    else:
        covered = sum(
            1
            for g in ground_truth
            if any(interval_intersection(g, p) >= 1 for p in predictions)
        )
        event_coverage = covered / m_gt

    return EventMetrics(
        iou_threshold=matching.iou_threshold,
        tp_ev=tp_ev,
        fp_ev=fp_ev,
        fn_ev=fn_ev,
        precision_ev=precision_ev,
        recall_ev=recall_ev,
        f1_ev=f1_ev,
        event_coverage=event_coverage,
        matched_iou=tuple(pair.iou for pair in matching.matched_pairs),
        recall_overlap=tuple(
            pair.intersection / pair.gt_interval.length for pair in matching.matched_pairs
        ),
        precision_overlap=tuple(
            pair.intersection / pair.pred_interval.length for pair in matching.matched_pairs
        ),
    )


def compute_false_alarm_metrics(
    ground_truth: Sequence[DiscreteInterval],
    predictions: Sequence[DiscreteInterval],
    matching: MatchingResult,
    series_length: int,
) -> FalseAlarmMetrics:
    """Compute DEC-M5 alert partition and FA_rate = (|E_pure| / N_norm) * 10^4."""
    series_length = require_discrete_integer(series_length, "series_length", minimum=1)

    gt_sorted = tuple(sorted(ground_truth, key=lambda iv: (iv.start, iv.end)))
    pred_sorted = tuple(sorted(predictions, key=lambda iv: (iv.start, iv.end)))
    if any(interval.end > series_length for interval in (*gt_sorted, *pred_sorted)):
        raise ValueError("evaluation intervals must fit within 1..series_length")

    # Binary ground-truth mask over 1..series_length
    anom_mask = [False] * series_length
    for g in gt_sorted:
        s = max(1, g.start)
        e = min(series_length, g.end)
        for idx in range(s - 1, e):
            anom_mask[idx] = True
    n_norm = sum(1 for flag in anom_mask if not flag)

    matched_gt = {pair.gt_index for pair in matching.matched_pairs}
    matched_pred = {pair.pred_index for pair in matching.matched_pairs}

    e_matched_count = len(matched_pred)
    e_ov_det_count = 0
    e_sub_count = 0
    e_pure_count = 0
    detected_event_alert_counts = [0] * len(gt_sorted)
    any_hit_alert_count = 0
    any_hit_incidence_count = 0

    # Count every positive-overlap alert/event incidence, independently of the
    # one-to-one matching. These counts define the DEC-M5 multiplicity metrics.
    for prediction in pred_sorted:
        hit_events = [
            index
            for index, event in enumerate(gt_sorted)
            if interval_intersection(prediction, event) >= 1
        ]
        if hit_events:
            any_hit_alert_count += 1
            any_hit_incidence_count += len(hit_events)
        for index in hit_events:
            if index in matched_gt:
                detected_event_alert_counts[index] += 1

    detected_event_count = len(matched_gt)
    detected_event_alert_incidence_count = sum(detected_event_alert_counts)
    detected_events_with_multiple_alerts = sum(
        count > 1 for count in detected_event_alert_counts
    )

    for j in matching.unmatched_pred_indices:
        p = pred_sorted[j]
        hits_det = any(interval_intersection(p, gt_sorted[i]) >= 1 for i in matched_gt)
        if hits_det:
            e_ov_det_count += 1
            continue
        hits_undet = any(
            interval_intersection(p, gt_sorted[i]) >= 1
            for i in range(len(gt_sorted))
            if i not in matched_gt
        )
        if hits_undet:
            e_sub_count += 1
        else:
            e_pure_count += 1

    fa_rate: float | Literal["N/A"] = (
        (e_pure_count / n_norm) * 10_000.0 if n_norm > 0 else "N/A"
    )
    fi: float | Literal["N/A"] = (
        detected_event_alert_incidence_count / detected_event_count
        if detected_event_count > 0
        else "N/A"
    )
    fef: float | Literal["N/A"] = (
        detected_events_with_multiple_alerts / detected_event_count
        if detected_event_count > 0
        else "N/A"
    )
    eoir: float | Literal["N/A"] = (
        (detected_event_alert_incidence_count - detected_event_count)
        / detected_event_alert_incidence_count
        if detected_event_alert_incidence_count > 0
        else "N/A"
    )
    omi: float | Literal["N/A"] = (
        any_hit_incidence_count / any_hit_alert_count
        if any_hit_alert_count > 0
        else "N/A"
    )

    return FalseAlarmMetrics(
        n_norm=n_norm,
        k_total=len(pred_sorted),
        e_matched_count=e_matched_count,
        e_ov_det_count=e_ov_det_count,
        e_sub_count=e_sub_count,
        e_pure_count=e_pure_count,
        fa_rate=fa_rate,
        detected_event_count=detected_event_count,
        detected_event_alert_incidence_count=detected_event_alert_incidence_count,
        detected_events_with_multiple_alerts=detected_events_with_multiple_alerts,
        any_hit_alert_count=any_hit_alert_count,
        any_hit_event_incidence_count=any_hit_incidence_count,
        fi=fi,
        fef=fef,
        eoir=eoir,
        omi=omi,
    )


def compute_delay_summary(
    mode: EvaluationMode,
    matching: MatchingResult,
    ground_truth: Sequence[DiscreteInterval] | None = None,
) -> DelaySummary:
    """Compute causal Mode A delays; Raw alarms and Offline Mode B report N/A."""
    matched_count = len(matching.matched_pairs)
    missed_count = len(matching.unmatched_gt_indices)

    if mode != EvaluationMode.CAUSAL:
        return DelaySummary(
            mode=mode,
            matched_count=matched_count,
            missed_count=missed_count,
            delays="N/A",
            normalized_delays="N/A",
            lead_times="N/A",
            median_delay="N/A",
            iqr_delay="N/A",
            mean_delay="N/A",
            std_delay="N/A",
            p90_delay="N/A",
            missed_event_durations=(
                tuple(sorted(ground_truth, key=lambda iv: (iv.start, iv.end))[idx].length
                      for idx in matching.unmatched_gt_indices)
                if ground_truth is not None
                else "N/A"
            ),
        )

    if matched_count == 0:
        return DelaySummary(
            mode=mode,
            matched_count=0,
            missed_count=missed_count,
            delays=(),
            normalized_delays=(),
            lead_times=(),
            median_delay="N/A",
            iqr_delay="N/A",
            mean_delay="N/A",
            std_delay="N/A",
            p90_delay="N/A",
            missed_event_durations=(
                tuple(sorted(ground_truth, key=lambda iv: (iv.start, iv.end))[idx].length
                      for idx in matching.unmatched_gt_indices)
                if ground_truth is not None
                else "N/A"
            ),
        )

    delays: list[int] = []
    norm_delays: list[float] = []
    lead_times: list[int] = []
    for pair in matching.matched_pairs:
        if pair.pred_interval.t_trig is None:
            raise ValueError("Causal Mode A requires t_trig on predicted intervals")
        t_trig = pair.pred_interval.t_trig
        d_i = max(0, t_trig - pair.gt_interval.start)
        delays.append(d_i)
        norm_delays.append(d_i / pair.gt_interval.length)
        lead_times.append(max(0, pair.gt_interval.start - t_trig))

    sorted_d = sorted(delays)
    q25 = _linear_quantile(sorted_d, 0.25)
    q75 = _linear_quantile(sorted_d, 0.75)
    missed_durations = (
        tuple(
            sorted(ground_truth, key=lambda iv: (iv.start, iv.end))[idx].length
            for idx in matching.unmatched_gt_indices
        )
        if ground_truth is not None
        else "N/A"
    )

    return DelaySummary(
        mode=mode,
        matched_count=matched_count,
        missed_count=missed_count,
        delays=tuple(delays),
        normalized_delays=tuple(norm_delays),
        lead_times=tuple(lead_times),
        median_delay=float(statistics.median(sorted_d)),
        iqr_delay=q75 - q25,
        mean_delay=float(statistics.mean(sorted_d)),
        std_delay=float(statistics.stdev(sorted_d)) if len(sorted_d) > 1 else "N/A",
        p90_delay=_linear_quantile(sorted_d, 0.9),
        missed_event_durations=missed_durations,
    )


def _linear_quantile(ordered_values: Sequence[float], probability: float) -> float:
    """Linear-interpolated quantile using h=(n-1)p, recorded for delay summaries."""
    if not ordered_values:
        raise ValueError("ordered_values must not be empty")
    position = (len(ordered_values) - 1) * probability
    lower = math.floor(position)
    upper = math.ceil(position)
    if lower == upper:
        return float(ordered_values[lower])
    weight = position - lower
    return float(ordered_values[lower] * (1.0 - weight) + ordered_values[upper] * weight)


def compute_pr_diagnostics(
    y_true: Sequence[int],
    scores: Sequence[float],
    max_buffer: int = 0,
) -> PRDiagnostics:
    """Return unavailable until PR-AUC/VUS-PR estimator definitions are approved."""
    if len(y_true) != len(scores):
        raise ValueError("y_true and scores must have equal length")
    max_buffer = require_discrete_integer(max_buffer, "max_buffer", minimum=0)
    if any(value not in (0, 1) for value in y_true):
        raise ValueError("y_true values must be binary {0, 1}")
    if any(not math.isfinite(float(score)) for score in scores):
        raise ValueError("scores must all be finite")
    return PRDiagnostics(
        pr_auc="N/A",
        vus_pr="N/A",
        positive_count=sum(1 for value in y_true if value == 1),
        total_count=len(y_true),
        unavailable_reason=(
            "The approved research documents name PR-AUC and VUS-PR but do not specify "
            "their estimators; no formula is inferred here."
        ),
    )


def evaluate_mode(
    mode: EvaluationMode,
    ground_truth: Sequence[DiscreteInterval],
    predictions: Sequence[DiscreteInterval],
    series_length: int,
    iou_thresholds: Sequence[float] = (0.1, 0.3, 0.5),
    primary_iou_threshold: float = 0.1,
    y_true_points: Sequence[int] | None = None,
    scores: Sequence[float] | None = None,
) -> ModeEvaluationReport:
    """Run complete DEC-M4 / DEC-M5 evaluation for a single mode (Raw, Causal, or Offline)."""
    series_length = require_discrete_integer(series_length, "series_length", minimum=1)
    if primary_iou_threshold not in iou_thresholds:
        raise ValueError("primary_iou_threshold must be included in iou_thresholds")
    ordered_gt = sorted(ground_truth, key=lambda iv: (iv.start, iv.end))
    for interval in (*ordered_gt, *predictions):
        if interval.end > series_length:
            raise ValueError("evaluation intervals must fit within 1..series_length")
    for interval in predictions:
        if interval.t_trig is not None and not interval.start <= interval.t_trig <= interval.end:
            raise ValueError("prediction t_trig must lie within its interval and series bounds")
    for previous, current in zip(ordered_gt, ordered_gt[1:]):
        if current.start <= previous.end + 1:
            raise ValueError("ground-truth intervals must be disjoint and coalesced")
    if (y_true_points is None) != (scores is None):
        raise ValueError("y_true_points and scores must be provided together")
    if y_true_points is not None and len(y_true_points) != series_length:
        raise ValueError("y_true_points length must equal series_length")
    if scores is not None and len(scores) != series_length:
        raise ValueError("scores length must equal series_length")

    matching_by_thresh: dict[float, MatchingResult] = {}
    metrics_by_thresh: dict[float, EventMetrics] = {}
    for thresh in iou_thresholds:
        m_res = match_events_exact(ground_truth, predictions, iou_threshold=thresh)
        matching_by_thresh[thresh] = m_res
        metrics_by_thresh[thresh] = compute_event_metrics(ground_truth, predictions, m_res)

    primary_match = matching_by_thresh[primary_iou_threshold]
    fa_metrics = compute_false_alarm_metrics(
        ground_truth, predictions, primary_match, series_length
    )
    delay_summary = compute_delay_summary(mode, primary_match, ground_truth)
    pr_diag = (
        compute_pr_diagnostics(y_true_points, scores)
        if y_true_points is not None and scores is not None
        else None
    )

    return ModeEvaluationReport(
        mode=mode,
        primary_iou_threshold=primary_iou_threshold,
        matching_by_threshold=matching_by_thresh,
        metrics_by_threshold=metrics_by_thresh,
        false_alarm_metrics=fa_metrics,
        delay_summary=delay_summary,
        pr_diagnostics=pr_diag,
    )
