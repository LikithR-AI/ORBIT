"""Telemetry Validation and Preprocessing module for ORBIT Synthetic-Data MVP."""

from backend.preprocessing.models import (
    ChannelStats,
    ChannelValidationResult,
    NormalizationParams,
    PreprocessedChannel,
    PreprocessedDataset,
    ValidationReport,
)
from backend.preprocessing.pipeline import PreprocessingPipeline
from backend.preprocessing.research import (
    CausalWindow,
    ChronologicalSplit,
    CoalescedInterval,
    CoalescedIntervalsResult,
    LaggedFeatureVector,
    build_causal_windows,
    build_lagged_command_features,
    coalesce_ground_truth_intervals,
    split_chronological,
)
from backend.preprocessing.validator import TelemetryValidator

__all__ = [
    "CausalWindow",
    "ChannelStats",
    "ChannelValidationResult",
    "ChronologicalSplit",
    "CoalescedInterval",
    "CoalescedIntervalsResult",
    "LaggedFeatureVector",
    "NormalizationParams",
    "PreprocessedChannel",
    "PreprocessedDataset",
    "PreprocessingPipeline",
    "TelemetryValidator",
    "ValidationReport",
    "build_causal_windows",
    "build_lagged_command_features",
    "coalesce_ground_truth_intervals",
    "split_chronological",
]
