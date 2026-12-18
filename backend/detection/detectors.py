"""Deterministic, causal anomaly detectors for ORBIT."""

from __future__ import annotations

import statistics
from abc import ABC, abstractmethod
from typing import Literal

from backend.detection.models import (
    DetectedAnomaly,
    DetectionReport,
    DetectorConfig,
)
from backend.preprocessing.models import PreprocessedChannel, PreprocessedDataset


def _classify_severity(
    peak_score: float, threshold: float
) -> Literal["low", "medium", "high", "critical"]:
    ratio = peak_score / threshold if threshold > 0.0 else peak_score
    if ratio >= 3.0:
        return "critical"
    if ratio >= 2.0:
        return "high"
    if ratio >= 1.3:
        return "medium"
    return "low"


def _group_contiguous_detections(
    channel: PreprocessedChannel,
    scores: list[float],
    threshold: float,
    method: str,
    baseline_ref: float,
    scale_ref: float,
) -> list[DetectedAnomaly]:
    """Group contiguous 1-based inclusive indices where score >= threshold."""
    detections: list[DetectedAnomaly] = []
    in_event = False
    start_idx = 0
    peak_score = 0.0
    peak_idx = 0

    for idx_0, score in enumerate(scores):
        idx_1 = idx_0 + 1
        if score >= threshold:
            if not in_event:
                in_event = True
                start_idx = idx_1
                peak_score = score
                peak_idx = idx_1
            elif score > peak_score:
                peak_score = score
                peak_idx = idx_1
        elif in_event:
            detections.append(
                DetectedAnomaly(
                    channel_id=channel.channel_id,
                    subsystem=channel.subsystem,
                    start=start_idx,
                    end=idx_1 - 1,
                    score=peak_score,
                    severity=_classify_severity(peak_score, threshold),
                    method=method,
                    evidence={
                        "threshold": threshold,
                        "peak_index": peak_idx,
                        "peak_value_normalized": channel.test_normalized[peak_idx - 1],
                        "baseline_ref": baseline_ref,
                        "scale_ref": scale_ref,
                        "causal": True,
                    },
                )
            )
            in_event = False

    if in_event:
        end_idx = len(scores)
        detections.append(
            DetectedAnomaly(
                channel_id=channel.channel_id,
                subsystem=channel.subsystem,
                start=start_idx,
                end=end_idx,
                score=peak_score,
                severity=_classify_severity(peak_score, threshold),
                method=method,
                evidence={
                    "threshold": threshold,
                    "peak_index": peak_idx,
                    "peak_value_normalized": channel.test_normalized[peak_idx - 1],
                    "baseline_ref": baseline_ref,
                    "scale_ref": scale_ref,
                    "causal": True,
                },
            )
        )

    return detections


class BaseDetector(ABC):
    """Base interface for modular, deterministic anomaly detectors."""

    method_name: str

    def __init__(self, config: DetectorConfig | None = None) -> None:
        self.config = config or DetectorConfig()

    def detect(self, dataset: PreprocessedDataset) -> DetectionReport:
        """Run detection across all channels without accessing ground_truth_intervals."""
        all_detections: list[DetectedAnomaly] = []
        for channel in dataset.channels.values():
            all_detections.extend(self._detect_channel(channel))
        return DetectionReport(
            method=self.method_name,
            provenance=dataset.provenance,
            detections=tuple(all_detections),
        )

    @abstractmethod
    def _detect_channel(self, channel: PreprocessedChannel) -> list[DetectedAnomaly]:
        """Score and group detections for a single preprocessed channel."""


class StatisticalThresholdDetector(BaseDetector):
    """Detects deviations from train mean/std using z-score magnitude."""

    method_name = "statistical_threshold"

    def _detect_channel(self, channel: PreprocessedChannel) -> list[DetectedAnomaly]:
        train = channel.train_normalized
        test = channel.test_normalized
        if not train or not test:
            return []

        mean_val = statistics.fmean(train)
        std_val = statistics.pstdev(train)
        scale = 1.0 if std_val == 0.0 else std_val
        scores = [abs(x - mean_val) / scale for x in test]

        return _group_contiguous_detections(
            channel=channel,
            scores=scores,
            threshold=self.config.z_threshold,
            method=self.method_name,
            baseline_ref=mean_val,
            scale_ref=scale,
        )


class RobustMadDetector(BaseDetector):
    """Detects deviations from train median/MAD using robust z-score magnitude."""

    method_name = "robust_mad"

    def _detect_channel(self, channel: PreprocessedChannel) -> list[DetectedAnomaly]:
        train = channel.train_normalized
        test = channel.test_normalized
        if not train or not test:
            return []

        med_val = statistics.median(train)
        mad_val = statistics.median(abs(x - med_val) for x in train)
        raw_scale = 1.4826 * mad_val
        scale = 1.0 if raw_scale == 0.0 else raw_scale
        scores = [abs(x - med_val) / scale for x in test]

        return _group_contiguous_detections(
            channel=channel,
            scores=scores,
            threshold=self.config.mad_threshold,
            method=self.method_name,
            baseline_ref=med_val,
            scale_ref=scale,
        )


class CausalChangeDetector(BaseDetector):
    """Detects sudden shifts and gradual drifts using a strictly trailing causal window."""

    method_name = "causal_change"

    def _detect_channel(self, channel: PreprocessedChannel) -> list[DetectedAnomaly]:
        train = channel.train_normalized
        test = channel.test_normalized
        if not train or not test:
            return []

        std_val = statistics.pstdev(train)
        scale = 1.0 if std_val == 0.0 else std_val
        w = self.config.window_size

        # Seed causal history from trailing train observations only (no future leakage)
        history = list(train[-w:])
        scores: list[float] = []
        for x in test:
            trailing_mean = statistics.fmean(history[-w:])
            scores.append(abs(x - trailing_mean) / scale)
            history.append(x)

        return _group_contiguous_detections(
            channel=channel,
            scores=scores,
            threshold=self.config.change_threshold,
            method=self.method_name,
            baseline_ref=statistics.fmean(train[-w:]),
            scale_ref=scale,
        )
