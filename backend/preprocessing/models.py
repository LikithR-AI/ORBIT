"""Data models for ORBIT Telemetry Validation and Preprocessing."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

from backend.synthetic.models import (
    GroundTruthInterval,
    Subsystem,
    SyntheticProvenance,
)


@dataclass(frozen=True)
class ChannelStats:
    """Summary statistics for a finite telemetry sequence."""

    count: int
    min_val: float
    max_val: float
    mean: float
    std: float
    median: float
    mad: float


@dataclass(frozen=True)
class ChannelValidationResult:
    """Validation outcome for a single telemetry channel."""

    channel_id: str
    is_valid: bool
    usable: bool
    train_invalid_count: int
    test_invalid_count: int
    command_invalid_count: int
    errors: tuple[str, ...]
    warnings: tuple[str, ...]
    train_stats: ChannelStats | None
    test_stats: ChannelStats | None


@dataclass(frozen=True)
class ValidationReport:
    """Structured validation report across a SyntheticDataset."""

    is_valid: bool
    provenance: SyntheticProvenance
    channel_results: dict[str, ChannelValidationResult]
    errors: tuple[str, ...]
    warnings: tuple[str, ...]


@dataclass(frozen=True)
class NormalizationParams:
    """Train-only fitted normalization parameters for a single channel."""

    method: Literal["robust_mad_z", "zscore"]
    center: float
    scale: float
    zero_scale_fallback: bool


@dataclass(frozen=True)
class PreprocessedChannel:
    """Normalized telemetry and preserved metadata for a single channel."""

    channel_id: str
    subsystem: Subsystem
    unit: str
    sampling_interval_s: float
    train_normalized: tuple[float, ...]
    test_normalized: tuple[float, ...]
    train_commands: tuple[tuple[int, ...], ...]
    test_commands: tuple[tuple[int, ...], ...]
    normalization_params: NormalizationParams
    ground_truth_intervals: tuple[GroundTruthInterval, ...]
    warnings: tuple[str, ...]


@dataclass(frozen=True)
class PreprocessedDataset:
    """Complete preprocessed dataset with provenance and transformation log."""

    provenance: SyntheticProvenance
    validation_report: ValidationReport
    channels: dict[str, PreprocessedChannel]
    transformation_log: tuple[str, ...]
