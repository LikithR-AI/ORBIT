"""Deterministic, explainable pattern recognition from detection evidence."""

from __future__ import annotations

from backend.incidents.models import Incident
from backend.reasoning.models import AnomalyPattern


def infer_patterns(incident: Incident) -> tuple[AnomalyPattern, ...]:
    """Infer anomaly patterns from detection intervals, scores, and multiplicity."""
    dets = incident.contributing_detections
    if not dets:
        return (AnomalyPattern.INSUFFICIENT_EVIDENCE,)

    patterns: list[AnomalyPattern] = []

    if any((d.length <= 3 and d.score >= 10.0) or (d.length == 1 and d.score >= 5.0) for d in dets):
        patterns.append(AnomalyPattern.POINT_SPIKE)

    if any(
        d.length >= 10 and d.method in ("statistical_threshold", "robust_mad")
        for d in dets
    ):
        patterns.append(AnomalyPattern.SUSTAINED_STEP_SHIFT)

    if any(
        (d.method == "causal_change" and d.length >= 4)
        or (d.length >= 5 and d.score < 6.0 and d.method in ("statistical_threshold", "robust_mad"))
        for d in dets
    ):
        patterns.append(AnomalyPattern.GRADUAL_DRIFT)

    channel_counts: dict[str, int] = {}
    for d in dets:
        channel_counts[d.channel_id] = channel_counts.get(d.channel_id, 0) + 1
    if any(count >= 2 for count in channel_counts.values()):
        patterns.append(AnomalyPattern.REPEATED_CHANNEL_ANOMALIES)

    if (
        len(incident.channel_ids) >= 2
        and "temporal_overlap:intervals_intersect" in incident.correlation_reasons
    ):
        patterns.append(AnomalyPattern.CROSS_CHANNEL_SIMULTANEOUS)

    if len(incident.subsystems) >= 2:
        patterns.append(AnomalyPattern.CROSS_SUBSYSTEM_ACTIVITY)

    if not patterns:
        patterns.append(AnomalyPattern.INSUFFICIENT_EVIDENCE)

    return tuple(patterns)


def infer_channel_patterns(incident: Incident) -> dict[str, tuple[AnomalyPattern, ...]]:
    """Infer channel-specific anomaly patterns per originating channel_id."""
    dets_by_ch: dict[str, list] = {}
    for d in incident.contributing_detections:
        dets_by_ch.setdefault(d.channel_id, []).append(d)

    result: dict[str, tuple[AnomalyPattern, ...]] = {}
    for ch_id in sorted(dets_by_ch.keys()):
        ch_dets = dets_by_ch[ch_id]
        ch_patterns: list[AnomalyPattern] = []

        if any((d.length <= 3 and d.score >= 10.0) or (d.length == 1 and d.score >= 5.0) for d in ch_dets):
            ch_patterns.append(AnomalyPattern.POINT_SPIKE)

        if any(
            d.length >= 10 and d.method in ("statistical_threshold", "robust_mad")
            for d in ch_dets
        ):
            ch_patterns.append(AnomalyPattern.SUSTAINED_STEP_SHIFT)

        if any(
            (d.method == "causal_change" and d.length >= 4)
            or (d.length >= 5 and d.score < 6.0 and d.method in ("statistical_threshold", "robust_mad"))
            for d in ch_dets
        ):
            ch_patterns.append(AnomalyPattern.GRADUAL_DRIFT)

        if len(ch_dets) >= 2:
            ch_patterns.append(AnomalyPattern.REPEATED_CHANNEL_ANOMALIES)

        if not ch_patterns:
            ch_patterns.append(AnomalyPattern.INSUFFICIENT_EVIDENCE)

        result[ch_id] = tuple(ch_patterns)
    return result
