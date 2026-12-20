"""Data models for the ORBIT Synthetic Spacecraft Telemetry Engine."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Literal

from backend.indices import require_discrete_integer


class Subsystem(str, Enum):
    """Supported synthetic spacecraft subsystems."""

    EPS = "EPS"
    TCS = "TCS"
    ADCS = "ADCS"
    COMMS = "COMMS"


class AnomalyScenarioType(str, Enum):
    """Supported deterministic anomaly injection scenarios."""

    POINT_SPIKE = "point_spike"
    STEP_SHIFT = "step_shift"
    DRIFT = "drift"
    CONTEXTUAL_COMMAND_MISMATCH = "contextual_command_mismatch"


@dataclass(frozen=True)
class AnomalyScenario:
    """Configuration for a single injected anomaly in a channel's test series."""

    channel_id: str
    scenario_type: AnomalyScenarioType
    start: int  # 1-based inclusive discrete index in test series
    end: int    # 1-based inclusive discrete index in test series
    magnitude: float
    severity: Literal["low", "medium", "high", "critical"] = "medium"
    command_index: int = 0  # 0-based index into command columns for contextual mismatch

    def __post_init__(self) -> None:
        start = require_discrete_integer(self.start, "start", minimum=1)
        end = require_discrete_integer(self.end, "end", minimum=1)
        command_index = require_discrete_integer(self.command_index, "command_index", minimum=0)
        if end < start:
            raise ValueError(
                f"Invalid inclusive interval [{self.start}, {self.end}] for {self.channel_id}"
            )
        object.__setattr__(self, "start", start)
        object.__setattr__(self, "end", end)
        object.__setattr__(self, "command_index", command_index)


@dataclass(frozen=True)
class ChannelConfig:
    """Configuration for a single synthetic telemetry channel."""

    channel_id: str
    subsystem: Subsystem
    unit: str
    train_length: int
    test_length: int
    sampling_interval_s: float = 1.0
    baseline_mean: float = 0.0
    baseline_amplitude: float = 0.25
    period_steps: float = 60.0
    noise_std: float = 0.03
    num_command_cols: int = 1
    command_effect: float = 0.15

    def __post_init__(self) -> None:
        object.__setattr__(self, "train_length", require_discrete_integer(self.train_length, "train_length", minimum=1))
        object.__setattr__(self, "test_length", require_discrete_integer(self.test_length, "test_length", minimum=1))
        object.__setattr__(self, "num_command_cols", require_discrete_integer(self.num_command_cols, "num_command_cols", minimum=0))


@dataclass(frozen=True)
class SpacecraftConfig:
    """Top-level configuration for synthetic spacecraft telemetry generation."""

    spacecraft_id: str = "ORBIT-SYNTH-01"
    seed: int = 42
    channels: tuple[ChannelConfig, ...] = field(default_factory=tuple)
    anomalies: tuple[AnomalyScenario, ...] = field(default_factory=tuple)


@dataclass(frozen=True)
class GroundTruthInterval:
    """Recorded ground-truth anomaly interval using 1-based inclusive discrete indices."""

    channel_id: str
    start: int
    end: int
    scenario_type: AnomalyScenarioType
    severity: str

    def __post_init__(self) -> None:
        start = require_discrete_integer(self.start, "start", minimum=1)
        end = require_discrete_integer(self.end, "end", minimum=1)
        if end < start:
            raise ValueError(f"Invalid inclusive interval [{start}, {end}]")
        object.__setattr__(self, "start", start)
        object.__setattr__(self, "end", end)

    @property
    def length(self) -> int:
        return self.end - self.start + 1


@dataclass(frozen=True)
class SyntheticProvenance:
    """Explicit provenance metadata distinguishing synthetic data from empirical NASA data."""

    generator_version: str
    seed: int
    spacecraft_id: str
    is_synthetic: bool = True
    data_source_label: str = "SYNTHETIC_MVP"
    nasa_smap_msl_compatible: bool = False


@dataclass(frozen=True)
class ChannelDataset:
    """Generated train/test telemetry, binary commands, and ground-truth labels for one channel."""

    channel_id: str
    subsystem: Subsystem
    unit: str
    sampling_interval_s: float
    train_telemetry: tuple[float, ...]
    train_commands: tuple[tuple[int, ...], ...]
    test_telemetry: tuple[float, ...]
    test_commands: tuple[tuple[int, ...], ...]
    ground_truth_intervals: tuple[GroundTruthInterval, ...]


@dataclass(frozen=True)
class SyntheticDataset:
    """Complete synthetic spacecraft dataset with provenance and per-channel data."""

    provenance: SyntheticProvenance
    channels: dict[str, ChannelDataset]
