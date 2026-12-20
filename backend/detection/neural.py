"""Shared pure-neural anomaly detector for the ORBIT analysis pipeline."""

from __future__ import annotations

import random

from backend.detection.detectors import BaseDetector, _group_contiguous_detections
from backend.detection.models import DetectionReport
from backend.ml.classifier import NeuralAnomalyClassifier, NeuralClassifierConfig
from backend.preprocessing.models import PreprocessedChannel, PreprocessedDataset


def _augment_window(window: tuple[float, ...], rng: random.Random) -> tuple[float, ...]:
    values = list(window)
    magnitude = rng.uniform(3.0, 8.0) * (-1.0 if rng.random() < 0.5 else 1.0)
    start = len(values) // 2
    scenario = rng.randrange(4)
    if scenario == 0:
        values[start] += magnitude
    elif scenario == 1:
        for index in range(start, len(values)):
            values[index] += magnitude
    elif scenario == 2:
        for index in range(start, len(values)):
            values[index] += magnitude * ((index - start + 1) / (len(values) - start))
    else:
        for index in range(start, len(values)):
            values[index] -= magnitude * 0.75
    return tuple(values)


def _examples(windows: tuple[tuple[float, ...], ...], rng: random.Random) -> list[tuple[tuple[float, ...], int]]:
    rows: list[tuple[tuple[float, ...], int]] = []
    for nominal in windows:
        rows.append((nominal, 0))
        rows.append((_augment_window(nominal, rng), 1))
    return rows


def _validation_threshold(
    classifier: NeuralAnomalyClassifier,
    validation_rows: list[tuple[tuple[float, ...], int]],
) -> float:
    probabilities = [classifier.predict_proba(features) for features, _ in validation_rows]
    labels = [label for _, label in validation_rows]
    best_threshold = 0.5
    best_key = (-1.0, -1.0, -1.0)
    for threshold in sorted({0.5, *probabilities}):
        predicted = [probability >= threshold for probability in probabilities]
        tp = sum(pred and label == 1 for pred, label in zip(predicted, labels))
        fp = sum(pred and label == 0 for pred, label in zip(predicted, labels))
        fn = sum((not pred) and label == 1 for pred, label in zip(predicted, labels))
        precision = tp / (tp + fp) if tp + fp else 0.0
        recall = tp / (tp + fn) if tp + fn else 0.0
        f1 = 2.0 * precision * recall / (precision + recall) if precision + recall else 0.0
        candidate = (f1, precision, threshold)
        if candidate > best_key:
            best_key = candidate
            best_threshold = threshold
    return float(best_threshold)


class NeuralClassifierDetector(BaseDetector):
    """Train one shared MLP across all normalized channels and detect test anomalies."""

    method_name = "neural_classifier"

    def __init__(self, seed: int = 42) -> None:
        super().__init__()
        self.seed = seed
        self.threshold = 0.5

    def detect(self, dataset: PreprocessedDataset) -> DetectionReport:
        channels = list(dataset.channels.values())
        train_rows: list[tuple[tuple[float, ...], int]] = []
        validation_rows: list[tuple[tuple[float, ...], int]] = []
        for channel_index, channel in enumerate(channels):
            windows = tuple(
                tuple(channel.train_normalized[index : index + 12])
                for index in range(len(channel.train_normalized) - 12 + 1)
            )
            validation_count = max(2, len(windows) // 5)
            rng = random.Random(self.seed + channel_index * 1009)
            train_rows.extend(_examples(windows[:-validation_count], rng))
            validation_rows.extend(_examples(windows[-validation_count:], rng))

        classifier = NeuralAnomalyClassifier(
            NeuralClassifierConfig(seed=self.seed, window_size=12, hidden_size=16, epochs=80)
        )
        classifier.fit(train_rows)
        self.threshold = _validation_threshold(classifier, validation_rows)

        detections = []
        for channel in channels:
            combined = tuple(channel.train_normalized) + tuple(channel.test_normalized)
            scores = classifier.score_series(combined, 0.0, 1.0)
            test_scores = [
                0.0 if score is None else float(score)
                for score in scores[len(channel.train_normalized) :]
            ]
            detections.extend(
                _group_contiguous_detections(
                    channel=channel,
                    scores=test_scores,
                    threshold=self.threshold,
                    method=self.method_name,
                    baseline_ref=0.0,
                    scale_ref=1.0,
                )
            )
        return DetectionReport(
            method=self.method_name,
            provenance=dataset.provenance,
            detections=tuple(detections),
        )

    def _detect_channel(self, channel: PreprocessedChannel) -> list:
        raise RuntimeError("NeuralClassifierDetector uses shared cross-channel detection")
