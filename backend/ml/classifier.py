"""Dependency-free shared neural anomaly classifier for ORBIT."""

from __future__ import annotations

import math
import random
import statistics
from dataclasses import dataclass
from typing import Sequence


@dataclass(frozen=True)
class NeuralClassifierConfig:
    window_size: int = 12
    hidden_size: int = 16
    epochs: int = 80
    learning_rate: float = 0.02
    l2: float = 1e-4
    seed: int = 42

    def __post_init__(self) -> None:
        if self.window_size < 2 or self.hidden_size < 1 or self.epochs < 1:
            raise ValueError("window_size >= 2, hidden_size >= 1, and epochs >= 1 are required")
        if not math.isfinite(self.learning_rate) or self.learning_rate <= 0:
            raise ValueError("learning_rate must be finite and > 0")
        if not math.isfinite(self.l2) or self.l2 < 0:
            raise ValueError("l2 must be finite and >= 0")


@dataclass(frozen=True)
class NeuralClassifierFit:
    train_loss: float
    train_sample_count: int
    parameters: dict[str, object]


class NeuralAnomalyClassifier:
    """A two-layer MLP predicting anomaly probability from telemetry windows."""

    def __init__(self, config: NeuralClassifierConfig | None = None) -> None:
        self.config = config or NeuralClassifierConfig()
        self._w1: list[list[float]] = []
        self._b1: list[float] = []
        self._w2: list[float] = []
        self._b2 = 0.0
        self.fit_result: NeuralClassifierFit | None = None

    def fit(self, rows: Sequence[tuple[Sequence[float], int]]) -> NeuralClassifierFit:
        if not rows:
            raise ValueError("training rows must not be empty")
        width = self.config.window_size
        checked: list[tuple[tuple[float, ...], int]] = []
        for features, label in rows:
            values = tuple(float(value) for value in features)
            if len(values) != width or not all(math.isfinite(value) for value in values):
                raise ValueError("each training window must contain finite window_size values")
            if label not in (0, 1):
                raise ValueError("labels must be binary {0, 1}")
            checked.append((values, int(label)))
        if not any(label == 0 for _, label in checked) or not any(label == 1 for _, label in checked):
            raise ValueError("training requires both normal and anomaly windows")

        rng = random.Random(self.config.seed)
        self._w1 = [[rng.uniform(-0.08, 0.08) for _ in range(width)] for _ in range(self.config.hidden_size)]
        self._b1 = [0.0] * self.config.hidden_size
        self._w2 = [rng.uniform(-0.08, 0.08) for _ in range(self.config.hidden_size)]
        self._b2 = 0.0
        last_loss = 0.0
        for _ in range(self.config.epochs):
            ordered = list(checked)
            rng.shuffle(ordered)
            total_loss = 0.0
            for features, label in ordered:
                hidden, probability = self._forward(features)
                clipped = min(max(probability, 1e-7), 1.0 - 1e-7)
                total_loss += -(label * math.log(clipped) + (1 - label) * math.log(1.0 - clipped))
                d_output = probability - label
                d_hidden = [
                    d_output * self._w2[index] * (1.0 - hidden[index] * hidden[index])
                    for index in range(self.config.hidden_size)
                ]
                for index in range(self.config.hidden_size):
                    self._w2[index] -= self.config.learning_rate * (
                        d_output * hidden[index] + self.config.l2 * self._w2[index]
                    )
                self._b2 -= self.config.learning_rate * d_output
                for hidden_index in range(self.config.hidden_size):
                    for feature_index in range(width):
                        self._w1[hidden_index][feature_index] -= self.config.learning_rate * (
                            d_hidden[hidden_index] * features[feature_index]
                            + self.config.l2 * self._w1[hidden_index][feature_index]
                        )
                    self._b1[hidden_index] -= self.config.learning_rate * d_hidden[hidden_index]
            last_loss = total_loss / len(checked)
        self.fit_result = NeuralClassifierFit(
            train_loss=last_loss,
            train_sample_count=len(checked),
            parameters={
                "model": "shared_orbit_neural_anomaly_classifier",
                "architecture": f"{width}->{self.config.hidden_size}->1",
                "hidden_activation": "tanh",
                "output_activation": "sigmoid",
                "loss": "binary_cross_entropy",
                "window_size": width,
                "hidden_size": self.config.hidden_size,
                "epochs": self.config.epochs,
                "learning_rate": self.config.learning_rate,
                "l2": self.config.l2,
                "seed": self.config.seed,
                "normalization": "per_channel_training_mean_std",
            },
        )
        return self.fit_result

    def predict_proba(self, features: Sequence[float]) -> float:
        if not self._w1:
            raise RuntimeError("fit must be called before predict_proba")
        values = tuple(float(value) for value in features)
        if len(values) != self.config.window_size or not all(math.isfinite(value) for value in values):
            raise ValueError("features must contain finite window_size values")
        return self._forward(values)[1]

    def score_series(self, values: Sequence[float], mean: float, scale: float) -> tuple[float | None, ...]:
        if not self._w1:
            raise RuntimeError("fit must be called before score_series")
        data = tuple(float(value) for value in values)
        if len(data) < self.config.window_size:
            raise ValueError("telemetry is shorter than window_size")
        if not math.isfinite(mean) or not math.isfinite(scale) or scale <= 0:
            raise ValueError("mean must be finite and scale must be finite and > 0")
        normalized = [(value - mean) / scale for value in data]
        scores: list[float | None] = [None] * (self.config.window_size - 1)
        for start in range(len(normalized) - self.config.window_size + 1):
            scores.append(self.predict_proba(normalized[start : start + self.config.window_size]))
        return tuple(scores)

    @staticmethod
    def normalization(values: Sequence[float]) -> tuple[float, float]:
        data = tuple(float(value) for value in values)
        if len(data) < 2 or not all(math.isfinite(value) for value in data):
            raise ValueError("normalization requires at least two finite values")
        mean = statistics.fmean(data)
        scale = math.sqrt(statistics.fmean((value - mean) ** 2 for value in data)) or 1.0
        return mean, scale

    def _forward(self, features: Sequence[float]) -> tuple[list[float], float]:
        hidden = [
            math.tanh(self._b1[index] + sum(
                self._w1[index][feature] * features[feature]
                for feature in range(self.config.window_size)
            ))
            for index in range(self.config.hidden_size)
        ]
        logit = self._b2 + sum(self._w2[index] * hidden[index] for index in range(self.config.hidden_size))
        probability = 1.0 / (1.0 + math.exp(-logit)) if logit >= 0 else math.exp(logit) / (1.0 + math.exp(logit))
        return hidden, probability
