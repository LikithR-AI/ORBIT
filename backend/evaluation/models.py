"""Data models for the ORBIT Research Evaluation Engine (DEC-M4, DEC-M5)."""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from typing import Literal

from backend.indices import require_discrete_integer


class EvaluationMode(str, Enum):
    """Evaluation modes defined by DEC-M4."""

    RAW = "raw"          # k_on=1, g_max=0
    CAUSAL = "causal"    # Mode A: strictly <= t, tracks t_trig
    OFFLINE = "offline"  # Mode B: retrospective, t_trig undefined (N/A)


@dataclass(frozen=True)
class DiscreteInterval:
    """1-based inclusive discrete interval [start, end] with optional causal trigger."""

    start: int
    end: int
    t_trig: int | None = None

    def __post_init__(self) -> None:
        start = require_discrete_integer(self.start, "start", minimum=1)
        end = require_discrete_integer(self.end, "end", minimum=1)
        if end < start:
            raise ValueError(f"Invalid 1-based inclusive interval [{self.start}, {self.end}]")
        object.__setattr__(self, "start", start)
        object.__setattr__(self, "end", end)
        if self.t_trig is not None:
            object.__setattr__(
                self,
                "t_trig",
                require_discrete_integer(self.t_trig, "t_trig", minimum=1),
            )

    @property
    def length(self) -> int:
        return self.end - self.start + 1


@dataclass(frozen=True)
class MatchedPair:
    """A single 1-to-1 matched (ground_truth, prediction) pair."""

    gt_index: int
    pred_index: int
    gt_interval: DiscreteInterval
    pred_interval: DiscreteInterval
    intersection: int
    union: int
    iou: float


@dataclass(frozen=True)
class MatchingResult:
    """Output of the Three-Stage Exact Integer Event-Matching Protocol (DEC-M5)."""

    iou_threshold: float
    m_star: int
    o_star: int
    matched_pairs: tuple[MatchedPair, ...]
    unmatched_gt_indices: tuple[int, ...]
    unmatched_pred_indices: tuple[int, ...]


@dataclass(frozen=True)
class EventMetrics:
    """Event-level detection metrics with DEC-M5 zero-denominator N/A policy."""

    iou_threshold: float
    tp_ev: int
    fp_ev: int
    fn_ev: int
    precision_ev: float | Literal["N/A"]
    recall_ev: float | Literal["N/A"]
    f1_ev: float | Literal["N/A"]
    event_coverage: float | Literal["N/A"]
    matched_iou: tuple[float, ...] = ()
    recall_overlap: tuple[float, ...] = ()
    precision_overlap: tuple[float, ...] = ()


@dataclass(frozen=True)
class FalseAlarmMetrics:
    """Alert partition and pure false-alarm rate metrics (DEC-M5)."""

    n_norm: int
    k_total: int
    e_matched_count: int
    e_ov_det_count: int
    e_sub_count: int
    e_pure_count: int
    fa_rate: float | Literal["N/A"]
    detected_event_count: int
    detected_event_alert_incidence_count: int
    detected_events_with_multiple_alerts: int
    any_hit_alert_count: int
    any_hit_event_incidence_count: int
    fi: float | Literal["N/A"]
    fef: float | Literal["N/A"]
    eoir: float | Literal["N/A"]
    omi: float | Literal["N/A"]


@dataclass(frozen=True)
class DelaySummary:
    """Causal Mode A detection delay summary; Offline Mode B reports N/A (DEC-M4, DEC-M5)."""

    mode: EvaluationMode
    matched_count: int
    missed_count: int
    delays: tuple[int, ...] | Literal["N/A"]
    normalized_delays: tuple[float, ...] | Literal["N/A"]
    lead_times: tuple[int, ...] | Literal["N/A"]
    median_delay: float | Literal["N/A"]
    iqr_delay: float | Literal["N/A"]
    mean_delay: float | Literal["N/A"]
    std_delay: float | Literal["N/A"]
    p90_delay: float | Literal["N/A"]
    missed_event_durations: tuple[int, ...] | Literal["N/A"]


@dataclass(frozen=True)
class PRDiagnostics:
    """Threshold-free point-level PR-AUC and VUS-PR diagnostics (no PA)."""

    pr_auc: float | Literal["N/A"]
    vus_pr: float | Literal["N/A"]
    positive_count: int
    total_count: int
    unavailable_reason: str | None = None


@dataclass(frozen=True)
class ModeEvaluationReport:
    """Complete DEC-M4 / DEC-M5 evaluation report for a single mode."""

    mode: EvaluationMode
    primary_iou_threshold: float
    matching_by_threshold: dict[float, MatchingResult]
    metrics_by_threshold: dict[float, EventMetrics]
    false_alarm_metrics: FalseAlarmMetrics
    delay_summary: DelaySummary
    pr_diagnostics: PRDiagnostics | None = None
