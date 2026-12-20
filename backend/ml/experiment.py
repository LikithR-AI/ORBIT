"""Full synthetic ML experiment and report generation for ORBIT."""

from __future__ import annotations

import hashlib
import json
import platform
import random
import statistics
import sys
from dataclasses import asdict
from pathlib import Path
from typing import Any, Iterable, Sequence

from backend.baselines import (
    DEFAULT_ALPHA,
    BaselineConfig,
    BaselineName,
    calibrate_mad_z,
    score_baseline,
)
from backend.evaluation import DiscreteInterval, EvaluationMode, evaluate_mode
from backend.ml.autoencoder import AutoencoderConfig, TemporalAutoencoder
from backend.ml.classifier import NeuralAnomalyClassifier, NeuralClassifierConfig
from backend.preprocessing import split_chronological
from backend.synthetic import SyntheticTelemetryEngine, default_spacecraft_config


GROUP_GAP = 2
MAD_Z = 3.0
NEURAL_NAME = "D1_temporal_dense_autoencoder"
NEURAL_CLASSIFIER_NAME = "D2_orbit_neural_classifier"
FULL_STACK_ALGORITHMS = tuple(name.value for name in BaselineName) + (
    NEURAL_NAME,
    NEURAL_CLASSIFIER_NAME,
)

ALGORITHM_DESCRIPTIONS = {
    BaselineName.UNIFORM_RANDOM.value: "Random null control",
    BaselineName.CONSTANT_POSITIVE.value: "Always-positive sanity control",
    BaselineName.GLOBAL_MAD.value: "Global robust median/MAD detector",
    BaselineName.ROLLING_MAD.value: "Causal rolling median/MAD detector",
    BaselineName.DIFF1.value: "First-difference change detector",
    BaselineName.RIDGE_AR.value: "Ridge autoregressive residual detector",
    BaselineName.RIDGE_ARX.value: "Ridge ARX detector with strictly lagged commands",
    BaselineName.ISOLATION_FOREST.value: "Windowed isolation-forest score",
    NEURAL_NAME: "Improved one-hidden-layer temporal reconstruction autoencoder",
    NEURAL_CLASSIFIER_NAME: "Shared pure neural anomaly classifier trained across all ORBIT channels",
}


def _intervals_from_alarms(alarms: Sequence[bool], gap: int = GROUP_GAP) -> tuple[DiscreteInterval, ...]:
    active = [index + 1 for index, alarm in enumerate(alarms) if alarm]
    if not active:
        return ()
    intervals: list[DiscreteInterval] = []
    start = end = trigger = active[0]
    for index in active[1:]:
        if index <= end + gap + 1:
            end = index
        else:
            intervals.append(DiscreteInterval(start, end, trigger))
            start = end = trigger = index
    intervals.append(DiscreteInterval(start, end, trigger))
    return tuple(intervals)


def _number(value: Any) -> float | None:
    return float(value) if isinstance(value, (int, float)) else None


def _average(values: Iterable[Any]) -> float | None:
    numbers = [float(value) for value in values if isinstance(value, (int, float))]
    return statistics.fmean(numbers) if numbers else None


def _evaluate_algorithm(
    name: str,
    scores: Sequence[float | None],
    threshold: float,
    channel: Any,
) -> dict[str, Any]:
    test_scores = tuple(
        score for score in scores[len(channel.train_telemetry) :]
        if score is not None
    )
    if len(test_scores) != len(channel.test_telemetry):
        raise ValueError(f"{name} produced an incomplete test score series")
    alarms = tuple(score >= threshold for score in test_scores)
    return _evaluate_alarms(name, alarms, threshold, channel)


def _evaluate_alarms(
    name: str,
    alarms: Sequence[bool],
    threshold: float | dict[str, float],
    channel: Any,
) -> dict[str, Any]:
    """Evaluate a point-aligned alarm sequence without exposing synthetic labels."""
    predictions = _intervals_from_alarms(alarms)
    ground_truth = tuple(
        DiscreteInterval(interval.start, interval.end)
        for interval in channel.ground_truth_intervals
    )
    y_true = [0] * len(channel.test_telemetry)
    for interval in ground_truth:
        for index in range(interval.start - 1, interval.end):
            y_true[index] = 1
    report = evaluate_mode(
        EvaluationMode.CAUSAL,
        ground_truth,
        predictions,
        len(channel.test_telemetry),
        y_true_points=y_true,
        scores=[1.0 if alarm else 0.0 for alarm in alarms],
    )
    primary = report.metrics_by_threshold[0.1]
    return {
        "algorithm": name,
        "threshold": threshold,
        "predicted_event_count": len(predictions),
        "precision": _number(primary.precision_ev),
        "recall": _number(primary.recall_ev),
        "f1": _number(primary.f1_ev),
        "event_coverage": _number(primary.event_coverage),
        "precision_percent": None if _number(primary.precision_ev) is None else _number(primary.precision_ev) * 100.0,
        "recall_percent": None if _number(primary.recall_ev) is None else _number(primary.recall_ev) * 100.0,
        "f1_percent": None if _number(primary.f1_ev) is None else _number(primary.f1_ev) * 100.0,
        "event_coverage_percent": None if _number(primary.event_coverage) is None else _number(primary.event_coverage) * 100.0,
        "false_alarm_rate_per_10000": _number(report.false_alarm_metrics.fa_rate),
        "causal_delay_samples": _number(report.delay_summary.mean_delay),
        "iou_threshold": 0.1,
        "evaluation_mode": "causal",
    }


def _threshold_from_calibration(
    scores: Sequence[float | None],
    split: Any,
    name: str,
    z_score: float = MAD_Z,
) -> float:
    calibration_scores = [
        float(score) for score in scores[split.cal_start - 1 : split.cal_end]
        if score is not None
    ]
    if name == BaselineName.UNIFORM_RANDOM.value:
        return 1.0 - DEFAULT_ALPHA
    calibration = calibrate_mad_z(calibration_scores, z_score)
    if not calibration.supported or calibration.threshold is None:
        raise ValueError(f"MAD-Z calibration unsupported for {name}")
    return float(calibration.threshold)


def _synthetic_training_anomaly(window: Sequence[float], rng: random.Random) -> tuple[float, ...]:
    """Create a labelled anomaly example from a nominal normalized window."""
    values = list(window)
    magnitude = rng.uniform(3.0, 8.0) * (-1.0 if rng.random() < 0.5 else 1.0)
    start = len(values) // 2
    scenario = rng.randrange(4)
    if scenario == 0:
        values[start] += magnitude
    elif scenario == 1:
        for index in range(start, len(values)):
            values[index] += magnitude
    elif scenario == 2:
        for index in range(start, len(values)):
            values[index] += magnitude * ((index - start + 1) / (len(values) - start))
    else:
        for index in range(start, len(values)):
            values[index] -= magnitude * 0.75
    return tuple(values)


def _classifier_examples(
    windows: Sequence[Sequence[float]], rng: random.Random
) -> list[tuple[tuple[float, ...], int]]:
    rows: list[tuple[tuple[float, ...], int]] = []
    for window in windows:
        nominal = tuple(float(value) for value in window)
        rows.append((nominal, 0))
        rows.append((_synthetic_training_anomaly(nominal, rng), 1))
    return rows


def _select_classifier_threshold(
    classifier: NeuralAnomalyClassifier,
    validation_rows: Sequence[tuple[tuple[float, ...], int]],
) -> tuple[float, dict[str, float]]:
    probabilities = [classifier.predict_proba(features) for features, _ in validation_rows]
    labels = [label for _, label in validation_rows]
    best: tuple[float, float, float, float] | None = None
    for threshold in sorted({0.5, *probabilities}):
        predicted = [probability >= threshold for probability in probabilities]
        tp = sum(pred and label == 1 for pred, label in zip(predicted, labels))
        fp = sum(pred and label == 0 for pred, label in zip(predicted, labels))
        fn = sum((not pred) and label == 1 for pred, label in zip(predicted, labels))
        tn = sum((not pred) and label == 0 for pred, label in zip(predicted, labels))
        precision = tp / (tp + fp) if tp + fp else 0.0
        recall = tp / (tp + fn) if tp + fn else 0.0
        f1 = 2.0 * precision * recall / (precision + recall) if precision + recall else 0.0
        fpr = fp / (fp + tn) if fp + tn else 0.0
        candidate = (f1, precision, threshold, fpr)
        if best is None or candidate[:3] > best[:3]:
            best = candidate
    assert best is not None
    return best[2], {
        "validation_f1": best[0],
        "validation_precision": best[1],
        "validation_false_positive_rate": best[3],
    }


def _aggregate(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    result: list[dict[str, Any]] = []
    for name in FULL_STACK_ALGORITHMS:
        selected = [row for row in rows if row["algorithm"] == name]
        if not selected:
            continue
        result.append({
            "algorithm": name,
            "description": ALGORITHM_DESCRIPTIONS[name],
            "channels_evaluated": len(selected),
            "precision_percent": _average(row["precision_percent"] for row in selected),
            "recall_percent": _average(row["recall_percent"] for row in selected),
            "f1_percent": _average(row["f1_percent"] for row in selected),
            "event_coverage_percent": _average(row["event_coverage_percent"] for row in selected),
            "false_alarm_rate_per_10000": _average(row["false_alarm_rate_per_10000"] for row in selected),
            "causal_delay_samples": _average(row["causal_delay_samples"] for row in selected),
            "aggregation": "macro mean across synthetic channel evaluations",
        })
    return result


def run_full_synthetic_experiment(seed: int = 42) -> dict[str, Any]:
    """Train and evaluate all approved MVP algorithms on deterministic synthetic data."""
    dataset = SyntheticTelemetryEngine().generate(default_spacecraft_config(seed=seed))
    rows: list[dict[str, Any]] = []
    split_manifest: dict[str, dict[str, int]] = {}
    classifier_train_rows: list[tuple[tuple[float, ...], int]] = []
    classifier_validation_rows: list[tuple[tuple[float, ...], int]] = []
    classifier_channels: dict[str, tuple[Any, float, float]] = {}
    for channel_id, channel in sorted(dataset.channels.items()):
        split = split_chronological(len(channel.train_telemetry), p_max=12, w_max=12)
        split_manifest[channel_id] = {
            "train_length": split.series_length,
            "fit_end": split.fit_end,
            "purge_start": split.purge_start or 0,
            "purge_end": split.purge_end or 0,
            "cal_start": split.cal_start,
            "cal_end": split.cal_end,
            "fit_samples": split.n_fit,
            "calibration_samples": split.n_cal,
        }
        all_values = channel.train_telemetry + channel.test_telemetry
        all_commands = channel.train_commands + channel.test_commands
        classifier_fit_values = channel.train_telemetry[: split.fit_end]
        channel_mean, channel_scale = NeuralAnomalyClassifier.normalization(classifier_fit_values)
        normalized_fit = tuple(
            (value - channel_mean) / channel_scale for value in classifier_fit_values
        )
        windows = tuple(
            normalized_fit[index : index + 12]
            for index in range(len(normalized_fit) - 12 + 1)
        )
        validation_count = max(2, len(windows) // 5)
        rng = random.Random(seed + len(classifier_channels) * 1009)
        classifier_train_rows.extend(_classifier_examples(windows[:-validation_count], rng))
        classifier_validation_rows.extend(_classifier_examples(windows[-validation_count:], rng))
        classifier_channels[channel_id] = (channel, channel_mean, channel_scale)
        for baseline in BaselineName:
            kwargs = {"commands": all_commands} if baseline == BaselineName.RIDGE_ARX else {}
            score_series = score_baseline(
                BaselineConfig(baseline, seed=seed, lag=5, window_size=10),
                all_values,
                split.n_fit,
                **kwargs,
            )
            threshold = _threshold_from_calibration(score_series.scores, split, baseline.value)
            row = _evaluate_algorithm(baseline.value, score_series.scores, threshold, channel)
            row["channel_id"] = channel_id
            row["fit_samples"] = score_series.fit_sample_count
            row["model_parameters"] = dict(score_series.parameters)
            rows.append(row)

        autoencoder = TemporalAutoencoder(
            AutoencoderConfig(seed=seed, window_size=12, hidden_size=10, epochs=100)
        )
        train_fit = channel.train_telemetry[: split.fit_end]
        autoencoder.fit(train_fit)
        auto_scores = autoencoder.score(all_values)
        threshold = _threshold_from_calibration(auto_scores.scores, split, NEURAL_NAME, z_score=4.0)
        row = _evaluate_algorithm(NEURAL_NAME, auto_scores.scores, threshold, channel)
        row["channel_id"] = channel_id
        row["fit_samples"] = auto_scores.fit_sample_count
        row["train_loss"] = auto_scores.train_loss
        row["model_parameters"] = auto_scores.parameters
        rows.append(row)


    # One shared pure neural classifier is trained across all normalized ORBIT
    # channels. No baseline score is an input to this model's decision path.
    classifier = NeuralAnomalyClassifier(
        NeuralClassifierConfig(seed=seed, window_size=12, hidden_size=16, epochs=80)
    )
    fit_result = classifier.fit(classifier_train_rows)
    classifier_threshold, validation_metrics = _select_classifier_threshold(
        classifier, classifier_validation_rows
    )
    for channel_id, (channel, channel_mean, channel_scale) in classifier_channels.items():
        classifier_scores = classifier.score_series(
            channel.train_telemetry + channel.test_telemetry,
            channel_mean,
            channel_scale,
        )
        row = _evaluate_algorithm(
            NEURAL_CLASSIFIER_NAME, classifier_scores, classifier_threshold, channel
        )
        row["channel_id"] = channel_id
        row["fit_samples"] = fit_result.train_sample_count
        row["train_loss"] = fit_result.train_loss
        row["validation_metrics"] = validation_metrics
        row["model_parameters"] = fit_result.parameters
        rows.append(row)

    configuration = {
        "seed": seed,
        "algorithms": list(FULL_STACK_ALGORITHMS),
        "threshold_calibration": "baseline training-calibration robust MAD-Z; pure neural classifier threshold selected on held-out labelled training-validation windows",
        "chronological_split": "fit / purge / calibration; no test labels used during fitting or threshold calibration",
        "event_group_gap": GROUP_GAP,
        "primary_iou_threshold": 0.1,
        "data_source": "SYNTHETIC_MVP",
    }
    identity = {
        "configuration": configuration,
        "generator_version": dataset.provenance.generator_version,
        "rows": rows,
    }
    experiment_id = hashlib.sha256(json.dumps(identity, sort_keys=True).encode("utf-8")).hexdigest()[:16]
    return {
        "experiment_id": f"ML-SYNTH-{experiment_id}",
        "status": "COMPLETED_SYNTHETIC_ONLY",
        "is_synthetic": True,
        "provenance": asdict(dataset.provenance),
        "configuration": configuration,
        "split_manifest": split_manifest,
        "algorithms": _aggregate(rows),
        "per_channel": rows,
        "agent_trace": [
            {"step": "retrieve_provenance", "status": "completed", "output": "SYNTHETIC_MVP metadata"},
            {"step": "train_and_evaluate_models", "status": "completed", "output": "10 deterministic algorithms including one shared pure neural classifier"},
            {"step": "rank_metrics", "status": "completed", "output": "macro event-level comparison"},
            {"step": "generate_report", "status": "completed", "output": "local Markdown and JSON report"},
        ],
        "generative_report_provider": "deterministic_template_generator",
        "limitations": [
            "These are synthetic-data metrics, not NASA/SMAP/MSL empirical results.",
            "F1 is reported as the primary percentage score; it is not a spacecraft health probability or operational accuracy guarantee.",
            "The neural model is a small dependency-free research baseline, not a production or flight-qualified network.",
            "The neural classifier learns from synthetic anomaly augmentations; independent real or separately generated validation data is required before claiming generalisation.",
            "The local agentic report generator is deterministic and evidence-grounded; no external generative model was called.",
            "Human review is required before interpreting an anomaly as a subsystem failure.",
        ],
        "environment": {
            "python": sys.version.split()[0],
            "platform": platform.platform(),
            "implementation": "standard_library_only_ml_runner",
        },
    }


def render_experiment_markdown(report: dict[str, Any]) -> str:
    """Generate a report suitable for a technical review or PPT source."""
    lines = [
        "# ORBIT Full ML Experiment Report",
        "",
        "## Executive result",
        "",
        "This report is generated from ORBIT's deterministic SYNTHETIC_MVP telemetry. It is not a real NASA dataset benchmark and must not be presented as one.",
        "",
        f"- Experiment: `{report['experiment_id']}`",
        f"- Status: `{report['status']}`",
        f"- Primary score: event-level F1 at IoU 0.1, averaged across synthetic channels",
        "",
        "## Algorithm comparison",
        "",
        "| Algorithm | Description | Precision % | Recall % | F1 % | Coverage % | FA / 10k | Delay |",
        "|---|---|---:|---:|---:|---:|---:|---:|",
    ]
    for row in report["algorithms"]:
        def fmt(value: Any) -> str:
            return "N/A" if value is None else f"{float(value):.2f}"
        lines.append(
            f"| `{row['algorithm']}` | {row['description']} | {fmt(row['precision_percent'])} | "
            f"{fmt(row['recall_percent'])} | {fmt(row['f1_percent'])} | {fmt(row['event_coverage_percent'])} | "
            f"{fmt(row['false_alarm_rate_per_10000'])} | {fmt(row['causal_delay_samples'])} |"
        )
    lines.extend([
        "",
        "## Methods",
        "",
        "- Baselines: robust MAD, causal rolling MAD, first difference, Ridge-AR, Ridge-ARX with strictly lagged commands, windowed isolation forest, and sanity controls.",
        "- Deep learning: a shared 12 -> 16 -> 1 neural anomaly classifier trained across all normalized ORBIT channels, plus a temporal autoencoder comparison.",
        "- Evaluation: chronological fit/purge/calibration split; causal event grouping; IoU 0.1 primary threshold; precision, recall, F1, event coverage, false-alarm rate, and causal delay.",
        "- Agentic/generative workflow: deterministic retrieval of experiment evidence, algorithm comparison, and this report generation. It does not claim an external LLM call.",
        "",
        "## Limitations",
        "",
        *[f"- {item}" for item in report["limitations"]],
        "",
        "## Reproducibility",
        "",
        f"- Seed: `{report['configuration']['seed']}`",
        f"- Data source: `{report['configuration']['data_source']}`",
        f"- Threshold calibration: `{report['configuration']['threshold_calibration']}`",
    ])
    return "\n".join(lines) + "\n"


def write_experiment_artifacts(report: dict[str, Any], output_dir: str | Path) -> tuple[Path, Path]:
    """Write JSON and Markdown artifacts for a local report/PPT workflow."""
    directory = Path(output_dir)
    directory.mkdir(parents=True, exist_ok=True)
    json_path = directory / "orbit_full_ml_experiment.json"
    markdown_path = directory / "orbit_full_ml_experiment.md"
    json_path.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    markdown_path.write_text(render_experiment_markdown(report), encoding="utf-8")
    return json_path, markdown_path
