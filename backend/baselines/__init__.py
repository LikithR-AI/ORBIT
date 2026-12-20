"""Reproducible, dependency-free research baselines."""

from backend.baselines.algorithms import score_baseline
from backend.baselines.calibration import (
    APPROVED_ALPHAS,
    DEFAULT_ALPHA,
    CalibrationMethod,
    CalibrationResult,
    calibrate_mad_z,
    calibrate_quantile,
)
from backend.baselines.models import BaselineConfig, BaselineName, BaselineScores
from backend.baselines.benchmark import run_synthetic_baseline_benchmark

__all__ = [
    "APPROVED_ALPHAS",
    "DEFAULT_ALPHA",
    "BaselineConfig",
    "BaselineName",
    "BaselineScores",
    "CalibrationMethod",
    "CalibrationResult",
    "calibrate_mad_z",
    "calibrate_quantile",
    "score_baseline",
    "run_synthetic_baseline_benchmark",
]
