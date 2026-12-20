"""Typed configuration and score records for DEC-M7 baselines."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Mapping

from backend.indices import require_discrete_integer


class BaselineName(str, Enum):
    """Frozen baseline identifiers from DEC-M7."""

    UNIFORM_RANDOM = "B0a_uniform_random"
    CONSTANT_POSITIVE = "B0b_constant_positive"
    GLOBAL_MAD = "B1_global_mad"
    ROLLING_MAD = "B2_causal_rolling_mad"
    DIFF1 = "B3_diff1"
    RIDGE_AR = "B4_ridge_ar"
    RIDGE_ARX = "B5_ridge_arx"
    ISOLATION_FOREST = "B6_if_window"


@dataclass(frozen=True)
class BaselineConfig:
    """Reproducible configuration for one baseline execution."""

    name: BaselineName
    seed: int = 42
    lag: int = 5
    window_size: int = 10
    ridge_alpha: float = 1.0
    n_trees: int = 100
    max_samples: int = 256

    def __post_init__(self) -> None:
        object.__setattr__(self, "lag", require_discrete_integer(self.lag, "lag", minimum=1))
        object.__setattr__(self, "window_size", require_discrete_integer(self.window_size, "window_size", minimum=1))
        object.__setattr__(self, "n_trees", require_discrete_integer(self.n_trees, "n_trees", minimum=1))
        object.__setattr__(self, "max_samples", require_discrete_integer(self.max_samples, "max_samples", minimum=2))
        object.__setattr__(self, "seed", require_discrete_integer(self.seed, "seed"))
        if self.ridge_alpha < 0:
            raise ValueError("ridge_alpha must be >= 0")


@dataclass(frozen=True)
class BaselineScores:
    """Point-aligned score series; None marks unavailable warm-up samples."""

    name: BaselineName
    scores: tuple[float | None, ...]
    fit_sample_count: int
    seed: int
    parameters: Mapping[str, object] = field(default_factory=dict)

    def __post_init__(self) -> None:
        object.__setattr__(
            self,
            "fit_sample_count",
            require_discrete_integer(self.fit_sample_count, "fit_sample_count", minimum=0),
        )
        object.__setattr__(self, "seed", require_discrete_integer(self.seed, "seed"))
        if not self.scores:
            raise ValueError("scores must not be empty")
