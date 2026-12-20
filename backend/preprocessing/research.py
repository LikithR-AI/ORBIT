"""Research-grade data preparation utilities for ORBIT (DEC-M2, DEC-M3, DEC-M6)."""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Literal, Sequence

from backend.indices import require_discrete_integer
from backend.synthetic.models import GroundTruthInterval


@dataclass(frozen=True)
class ChronologicalSplit:
    """Deterministic chronological train-fit / purge / train-cal split (DEC-M3).

    All boundaries use 1-based inclusive discrete indices.
    """

    series_length: int
    n_fit: int
    n_purge: int
    n_cal: int
    n_eff: int
    fit_ratio: float
    fit_start: int
    fit_end: int
    purge_start: int | None
    purge_end: int | None
    cal_start: int
    cal_end: int

    def slice_sequence(self, sequence: Sequence[object]) -> tuple[tuple[object, ...], tuple[object, ...]]:
        """Return (D_train-fit, D_train-cal) slices without mutating the input sequence."""
        if len(sequence) != self.series_length:
            raise ValueError(
                f"Sequence length {len(sequence)} does not match split series_length {self.series_length}"
            )
        train_fit = tuple(sequence[self.fit_start - 1 : self.fit_end])
        train_cal = tuple(sequence[self.cal_start - 1 : self.cal_end])
        return train_fit, train_cal


def split_chronological(
    series_length: int,
    p_max: int = 0,
    w_max: int = 1,
    n_purge: int | None = None,
    fit_ratio: float = 0.8,
) -> ChronologicalSplit:
    """Compute a deterministic chronological split with purge gap per DEC-M3."""
    series_length = require_discrete_integer(series_length, "series_length", minimum=2)
    p_max = require_discrete_integer(p_max, "p_max", minimum=0)
    w_max = require_discrete_integer(w_max, "w_max", minimum=0)
    if n_purge is not None:
        n_purge = require_discrete_integer(n_purge, "n_purge", minimum=0)
    if not (0.0 < fit_ratio < 1.0):
        raise ValueError(f"fit_ratio must be in (0, 1), got {fit_ratio}")

    min_purge = max(p_max, w_max)
    resolved_purge = min_purge if n_purge is None else n_purge
    if resolved_purge < min_purge:
        raise ValueError(
            f"n_purge ({resolved_purge}) must be >= max(p_max, w_max) ({min_purge})"
        )

    n_eff = series_length - resolved_purge
    if n_eff < 2:
        raise ValueError(
            f"Infeasible split: n_eff = {series_length} - {resolved_purge} = {n_eff} < 2"
        )

    n_fit = math.floor(fit_ratio * n_eff)
    n_cal = n_eff - n_fit
    if n_fit < 1 or n_cal < 1:
        raise ValueError(
            f"Infeasible split: n_fit={n_fit}, n_cal={n_cal} must both be >= 1"
        )

    fit_start = 1
    fit_end = n_fit
    purge_start = n_fit + 1 if resolved_purge > 0 else None
    purge_end = n_fit + resolved_purge if resolved_purge > 0 else None
    cal_start = n_fit + resolved_purge + 1
    cal_end = series_length

    return ChronologicalSplit(
        series_length=series_length,
        n_fit=n_fit,
        n_purge=resolved_purge,
        n_cal=n_cal,
        n_eff=n_eff,
        fit_ratio=fit_ratio,
        fit_start=fit_start,
        fit_end=fit_end,
        purge_start=purge_start,
        purge_end=purge_end,
        cal_start=cal_start,
        cal_end=cal_end,
    )


@dataclass(frozen=True)
class CoalescedInterval:
    """A single coalesced ground-truth interval using 1-based inclusive discrete indices."""

    start: int
    end: int
    source_count: int

    def __post_init__(self) -> None:
        start = require_discrete_integer(self.start, "start", minimum=1)
        end = require_discrete_integer(self.end, "end", minimum=1)
        source_count = require_discrete_integer(self.source_count, "source_count", minimum=1)
        if end < start:
            raise ValueError(f"Invalid 1-based inclusive interval [{start}, {end}]")
        object.__setattr__(self, "start", start)
        object.__setattr__(self, "end", end)
        object.__setattr__(self, "source_count", source_count)

    @property
    def length(self) -> int:
        return self.end - self.start + 1


@dataclass(frozen=True)
class CoalescedIntervalsResult:
    """Preserved original annotations G_orig and coalesced disjoint intervals G (DEC-M2)."""

    g_orig: tuple[GroundTruthInterval, ...]
    g_coalesced: tuple[CoalescedInterval, ...]
    m_orig: int
    m: int


def coalesce_ground_truth_intervals(
    intervals: Sequence[GroundTruthInterval],
) -> CoalescedIntervalsResult:
    """Deterministically coalesce overlapping/adjacent intervals while preserving G_orig."""
    g_orig = tuple(intervals)
    channel_ids = {iv.channel_id for iv in g_orig}
    if len(channel_ids) > 1:
        raise ValueError("coalescing must be performed separately for each channel")
    for iv in g_orig:
        start = require_discrete_integer(iv.start, "ground-truth start", minimum=1)
        end = require_discrete_integer(iv.end, "ground-truth end", minimum=1)
        if end < start:
            raise ValueError(f"Invalid 1-based inclusive interval [{iv.start}, {iv.end}]")

    if not g_orig:
        return CoalescedIntervalsResult(g_orig=g_orig, g_coalesced=(), m_orig=0, m=0)

    sorted_ivs = sorted(g_orig, key=lambda iv: (iv.start, iv.end))
    merged: list[CoalescedInterval] = []
    cur_start = sorted_ivs[0].start
    cur_end = sorted_ivs[0].end
    cur_count = 1

    for iv in sorted_ivs[1:]:
        if iv.start <= cur_end + 1:
            cur_end = max(cur_end, iv.end)
            cur_count += 1
        else:
            merged.append(CoalescedInterval(start=cur_start, end=cur_end, source_count=cur_count))
            cur_start = iv.start
            cur_end = iv.end
            cur_count = 1

    merged.append(CoalescedInterval(start=cur_start, end=cur_end, source_count=cur_count))
    g_coalesced = tuple(merged)
    return CoalescedIntervalsResult(
        g_orig=g_orig,
        g_coalesced=g_coalesced,
        m_orig=len(g_orig),
        m=len(g_coalesced),
    )


@dataclass(frozen=True)
class CausalWindow:
    """Causal trailing window ending at 1-based discrete index t (inclusive)."""

    t: int
    start: int
    end: int
    values: tuple[float, ...]

    def __post_init__(self) -> None:
        t = require_discrete_integer(self.t, "t", minimum=1)
        start = require_discrete_integer(self.start, "start", minimum=1)
        end = require_discrete_integer(self.end, "end", minimum=1)
        if start > end or end != t or len(self.values) != end - start + 1:
            raise ValueError("CausalWindow indices and values must describe one inclusive window ending at t")
        object.__setattr__(self, "t", t)
        object.__setattr__(self, "start", start)
        object.__setattr__(self, "end", end)


def build_causal_windows(
    telemetry: Sequence[float],
    window_size: int,
) -> tuple[CausalWindow, ...]:
    """Generate deterministic causal trailing windows [t - W + 1, ..., t] (no future > t)."""
    window_size = require_discrete_integer(window_size, "window_size", minimum=1)
    n = len(telemetry)
    if not all(math.isfinite(float(value)) for value in telemetry):
        raise ValueError("telemetry values must all be finite")
    if n < window_size:
        raise ValueError(
            f"Insufficient telemetry length {n} for window_size {window_size}"
        )

    windows: list[CausalWindow] = []
    for t in range(window_size, n + 1):
        start = t - window_size + 1
        vals = tuple(float(x) for x in telemetry[start - 1 : t])
        windows.append(CausalWindow(t=t, start=start, end=t, values=vals))
    return tuple(windows)


@dataclass(frozen=True)
class LaggedFeatureVector:
    """Causal feature vector at 1-based target index t (DEC-M6)."""

    t: int
    mode: Literal["telemetry_only", "command_conditioned"]
    telemetry_lags: tuple[float, ...]
    command_lags: tuple[tuple[int, ...], ...]

    def __post_init__(self) -> None:
        object.__setattr__(self, "t", require_discrete_integer(self.t, "t", minimum=1))


def build_lagged_command_features(
    telemetry: Sequence[float],
    commands: Sequence[Sequence[int]] | None = None,
    telemetry_lag: int = 1,
    command_lag: int = 1,
    include_commands: bool = False,
) -> tuple[LaggedFeatureVector, ...]:
    """Build strictly historical telemetry and strictly lagged (l >= 1) command features."""
    telemetry_lag = require_discrete_integer(telemetry_lag, "telemetry_lag", minimum=1)
    command_lag = require_discrete_integer(command_lag, "command_lag", minimum=1)
    n = len(telemetry)
    if not all(math.isfinite(float(value)) for value in telemetry):
        raise ValueError("telemetry values must all be finite")

    if include_commands:
        if commands is None:
            raise ValueError("commands must be provided when include_commands=True")
        if len(commands) != n:
            raise ValueError(
                f"commands length ({len(commands)}) must match telemetry length ({n})"
            )
        row_width: int | None = None
        for row in commands:
            if row_width is None:
                row_width = len(row)
            elif len(row) != row_width:
                raise ValueError("command rows must have consistent widths")
            if any(value not in (0, 1) for value in row):
                raise ValueError("command values must be binary {0, 1}")
        if row_width == 0:
            raise ValueError("command-conditioned features require at least one command column")
        min_history = max(telemetry_lag, command_lag)
        mode: Literal["telemetry_only", "command_conditioned"] = "command_conditioned"
    else:
        min_history = telemetry_lag
        mode = "telemetry_only"

    if n <= min_history:
        raise ValueError(
            f"Insufficient telemetry length {n} for required history {min_history}"
        )

    features: list[LaggedFeatureVector] = []
    for t in range(min_history + 1, n + 1):
        t_lags = tuple(float(x) for x in telemetry[t - telemetry_lag - 1 : t - 1])
        if include_commands and commands is not None:
            c_lags = tuple(
                tuple(int(v) for v in commands[idx])
                for idx in range(t - command_lag - 1, t - 1)
            )
        else:
            c_lags = ()
        features.append(
            LaggedFeatureVector(
                t=t,
                mode=mode,
                telemetry_lags=t_lags,
                command_lags=c_lags,
            )
        )
    return tuple(features)
