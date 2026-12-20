"""Train-cal-only threshold calibration rules defined by DEC-M3."""

from __future__ import annotations

import math
import statistics
from dataclasses import dataclass
from enum import Enum
from typing import Sequence


APPROVED_ALPHAS = (0.01, 0.005, 0.001)
DEFAULT_ALPHA = 0.005


class CalibrationMethod(str, Enum):
    QUANTILE = "empirical_tail_quantile"
    MAD_Z = "robust_mad_z"


@dataclass(frozen=True)
class CalibrationResult:
    """Threshold plus explicit support and estimator provenance."""

    method: CalibrationMethod
    threshold: float | None
    alpha: float | None
    score_count: int
    supported: bool
    estimator: str
    warning: str | None = None


def _validated_scores(scores: Sequence[float]) -> tuple[float, ...]:
    values = tuple(float(score) for score in scores)
    if not values:
        raise ValueError("calibration scores must not be empty")
    if not all(math.isfinite(value) for value in values):
        raise ValueError("calibration scores must all be finite")
    return values


def calibrate_quantile(
    scores: Sequence[float], alpha: float = DEFAULT_ALPHA
) -> CalibrationResult:
    """Calibrate the type-1 inverse empirical CDF quantile on train-cal scores only.

    A tail level is marked unsupported if fewer than one expected calibration
    observation lies in that tail (alpha * n < 1). The order-statistic estimator
    is explicitly recorded so results do not depend on a library default.
    """
    if alpha not in APPROVED_ALPHAS:
        raise ValueError(f"alpha must be one of {APPROVED_ALPHAS}, got {alpha}")
    values = _validated_scores(scores)
    minimum_count = math.ceil(1.0 / alpha)
    if len(values) < minimum_count:
        return CalibrationResult(
            method=CalibrationMethod.QUANTILE,
            threshold=None,
            alpha=alpha,
            score_count=len(values),
            supported=False,
            estimator="type-1 inverse empirical CDF (order statistic)",
            warning=f"Requires at least {minimum_count} calibration scores for alpha={alpha}.",
        )

    ordered = sorted(values)
    rank = math.ceil((1.0 - alpha) * len(ordered))
    threshold = ordered[max(0, min(len(ordered) - 1, rank - 1))]
    return CalibrationResult(
        method=CalibrationMethod.QUANTILE,
        threshold=threshold,
        alpha=alpha,
        score_count=len(values),
        supported=True,
        estimator="type-1 inverse empirical CDF (order statistic)",
    )


def calibrate_mad_z(scores: Sequence[float], z_score: float = 3.0) -> CalibrationResult:
    """Secondary Robust MAD-Z threshold, computed solely from train-cal scores."""
    if not math.isfinite(z_score) or z_score <= 0:
        raise ValueError("z_score must be finite and > 0")
    values = _validated_scores(scores)
    center = statistics.median(values)
    mad = statistics.median(abs(value - center) for value in values)
    threshold = center + z_score * 1.4826 * mad
    warning = "Calibration MAD is zero; threshold equals the calibration median." if mad == 0 else None
    return CalibrationResult(
        method=CalibrationMethod.MAD_Z,
        threshold=threshold,
        alpha=None,
        score_count=len(values),
        supported=True,
        estimator="median + z * 1.4826 * median absolute deviation",
        warning=warning,
    )
