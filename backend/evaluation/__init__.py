"""ORBIT Research Evaluation Engine (DEC-M4, DEC-M5)."""

from backend.evaluation.matching import interval_intersection, match_events_exact
from backend.evaluation.metrics import (
    compute_delay_summary,
    compute_event_metrics,
    compute_false_alarm_metrics,
    compute_pr_diagnostics,
    evaluate_mode,
)
from backend.evaluation.models import (
    DelaySummary,
    DiscreteInterval,
    EvaluationMode,
    EventMetrics,
    FalseAlarmMetrics,
    MatchedPair,
    MatchingResult,
    ModeEvaluationReport,
    PRDiagnostics,
)

__all__ = [
    "DelaySummary",
    "DiscreteInterval",
    "EvaluationMode",
    "EventMetrics",
    "FalseAlarmMetrics",
    "MatchedPair",
    "MatchingResult",
    "ModeEvaluationReport",
    "PRDiagnostics",
    "compute_delay_summary",
    "compute_event_metrics",
    "compute_false_alarm_metrics",
    "compute_pr_diagnostics",
    "evaluate_mode",
    "interval_intersection",
    "match_events_exact",
]
