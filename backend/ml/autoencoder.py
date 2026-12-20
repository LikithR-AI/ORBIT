"""Small deterministic temporal autoencoder for the ORBIT synthetic MVP.

This module deliberately uses only the Python standard library.  It is a
research baseline, not a flight-qualified or production deep-learning model.
The model is trained on chronological training telemetry only and scores test
windows by reconstruction error.
"""

from __future__ import annotations

import math
import random
import statistics
from dataclasses import dataclass
from typing import Sequence


@dataclass(frozen=True)
class AutoencoderConfig:
    """Reproducible one-hidden-layer temporal autoencoder configuration."""

    window_size: int = 12
    hidden_size: int = 6
    epochs: int = 60
    learning_rate: float = 0.025
    l2: float = 1e-4
    seed: int = 42

    def __post_init__(self) -> None:
        if self.window_size < 2:
            raise ValueError("window_size must be >= 2")
        if self.hidden_size < 1:
            raise ValueError("hidden_size must be >= 1")
        if self.epochs < 1:
            raise ValueError("epochs must be >= 1")
        if not math.isfinite(self.learning_rate) or self.learning_rate <= 0:
            raise ValueError("learning_rate must be finite and > 0")
        if not math.isfinite(self.l2) or self.l2 < 0:
            raise ValueError("l2 must be finite and >= 0")


@dataclass(frozen=True)
class AutoencoderScores:
    """Point-aligned reconstruction scores; warm-up points are unavailable."""

    scores: tuple[float | None, ...]
    train_loss: float
    fit_sample_count: int
    parameters: dict[str, object]


class TemporalAutoencoder:
    """A compact tanh autoencoder trained with deterministic SGD."""

    def __init__(self, config: AutoencoderConfig | None = None) -> None:
        self.config = config or AutoencoderConfig()
        self._mean = 0.0
        self._scale = 1.0
        self._w1: list[list[float]] = []
        self._b1: list[float] = []
        self._w2: list[list[float]] = []
        self._b2: list[float] = []
        self._fit_count = 0
        self._train_loss = 0.0

    @staticmethod
    def _finite(values: Sequence[float]) -> tuple[float, ...]:
        result = tuple(float(value) for value in values)
        if len(result) < 2:
            raise ValueError("telemetry must contain at least two finite values")
        if not all(math.isfinite(value) for value in result):
            raise ValueError("telemetry values must all be finite")
        return result

    def fit(self, values: Sequence[float]) -> "TemporalAutoencoder":
        """Fit on training telemetry only."""
        data = self._finite(values)
        if len(data) < self.config.window_size:
            raise ValueError("training telemetry is shorter than window_size")
        self._mean = statistics.fmean(data)
        variance = statistics.fmean((value - self._mean) ** 2 for value in data)
        self._scale = math.sqrt(variance) or 1.0
        normalized = [(value - self._mean) / self._scale for value in data]
        width = self.config.window_size
        rng = random.Random(self.config.seed)
        self._w1 = [
            [rng.uniform(-0.12, 0.12) for _ in range(width)]
            for _ in range(self.config.hidden_size)
        ]
        self._b1 = [0.0] * self.config.hidden_size
        self._w2 = [
            [rng.uniform(-0.12, 0.12) for _ in range(self.config.hidden_size)]
            for _ in range(width)
        ]
        self._b2 = [0.0] * width
        windows = [normalized[start : start + width] for start in range(len(normalized) - width + 1)]

        last_loss = 0.0
        for _ in range(self.config.epochs):
            total_loss = 0.0
            for window in windows:
                hidden, output = self._forward(window)
                errors = [output[i] - window[i] for i in range(width)]
                total_loss += statistics.fmean(error * error for error in errors)
                d_output = [2.0 * error / width for error in errors]
                d_hidden = [
                    sum(self._w2[out_idx][hidden_idx] * d_output[out_idx] for out_idx in range(width))
                    * (1.0 - hidden[hidden_idx] * hidden[hidden_idx])
                    for hidden_idx in range(self.config.hidden_size)
                ]
                for out_idx in range(width):
                    for hidden_idx in range(self.config.hidden_size):
                        self._w2[out_idx][hidden_idx] -= self.config.learning_rate * (
                            d_output[out_idx] * hidden[hidden_idx]
                            + self.config.l2 * self._w2[out_idx][hidden_idx]
                        )
                    self._b2[out_idx] -= self.config.learning_rate * d_output[out_idx]
                for hidden_idx in range(self.config.hidden_size):
                    for input_idx in range(width):
                        self._w1[hidden_idx][input_idx] -= self.config.learning_rate * (
                            d_hidden[hidden_idx] * window[input_idx]
                            + self.config.l2 * self._w1[hidden_idx][input_idx]
                        )
                    self._b1[hidden_idx] -= self.config.learning_rate * d_hidden[hidden_idx]
            last_loss = total_loss / len(windows)
        self._fit_count = len(windows)
        self._train_loss = last_loss
        return self

    def score(self, values: Sequence[float]) -> AutoencoderScores:
        """Score point-aligned windows using weights fitted by :meth:`fit`."""
        if not self._w1:
            raise RuntimeError("fit must be called before score")
        data = self._finite(values)
        width = self.config.window_size
        if len(data) < width:
            raise ValueError("telemetry is shorter than window_size")
        normalized = [(value - self._mean) / self._scale for value in data]
        scores: list[float | None] = [None] * (width - 1)
        for start in range(len(normalized) - width + 1):
            window = normalized[start : start + width]
            _, output = self._forward(window)
            scores.append(statistics.fmean((output[i] - window[i]) ** 2 for i in range(width)))
        return AutoencoderScores(
            scores=tuple(scores),
            train_loss=self._train_loss,
            fit_sample_count=self._fit_count,
            parameters={
                "model": "temporal_dense_autoencoder",
                "window_size": width,
                "hidden_size": self.config.hidden_size,
                "epochs": self.config.epochs,
                "learning_rate": self.config.learning_rate,
                "l2": self.config.l2,
                "seed": self.config.seed,
                "normalization": "training_mean_std",
            },
        )

    def _forward(self, window: Sequence[float]) -> tuple[list[float], list[float]]:
        hidden = [
            math.tanh(self._b1[hidden_idx] + sum(
                self._w1[hidden_idx][input_idx] * window[input_idx]
                for input_idx in range(self.config.window_size)
            ))
            for hidden_idx in range(self.config.hidden_size)
        ]
        output = [
            self._b2[out_idx] + sum(
                self._w2[out_idx][hidden_idx] * hidden[hidden_idx]
                for hidden_idx in range(self.config.hidden_size)
            )
            for out_idx in range(self.config.window_size)
        ]
        return hidden, output
