"""Synthetic-only DEC-M7 benchmark runner and reproducible result serialization."""

from __future__ import annotations

import hashlib
import json
import math
import platform
import statistics
import subprocess
import sys
import time
from dataclasses import asdict
from pathlib import Path
from typing import Any, Iterable, Sequence

from backend.indices import require_discrete_integer
from backend.baselines import (
    APPROVED_ALPHAS,
    DEFAULT_ALPHA,
    BaselineConfig,
    BaselineName,
    calibrate_mad_z,
    calibrate_quantile,
    score_baseline,
)
from backend.evaluation import DiscreteInterval, EvaluationMode, evaluate_mode
from backend.preprocessing import split_chronological
from backend.synthetic import SyntheticTelemetryEngine, default_spacecraft_config


CAUSAL_GROUP_GAP = 2
MAD_Z = 3.0


def _intervals_from_alarms(alarms: Sequence[bool], gap: int, causal: bool) -> tuple[DiscreteInterval, ...]:
    gap = require_discrete_integer(gap, "gap", minimum=0)
    active = [idx + 1 for idx, alarm in enumerate(alarms) if alarm]
    if not active:
        return ()
    intervals: list[DiscreteInterval] = []
    start = end = trigger = active[0]
    for index in active[1:]:
        if index <= end + gap + 1:
            end = index
        else:
            intervals.append(DiscreteInterval(start, end, trigger if causal else None))
            start = end = trigger = index
    intervals.append(DiscreteInterval(start, end, trigger if causal else None))
    return tuple(intervals)


def _mode_record(report: Any) -> dict[str, Any]:
    return {
        "mode": report.mode.value,
        "iou_thresholds": {
            str(threshold): asdict(metrics)
            for threshold, metrics in report.metrics_by_threshold.items()
        },
        "matching": {
            str(threshold): {
                "cardinality": result.m_star,
                "intersection_sum": result.o_star,
                "matched": len(result.matched_pairs),
                "matched_pairs": [asdict(pair) for pair in result.matched_pairs],
                "unmatched_ground_truth_indices": result.unmatched_gt_indices,
                "unmatched_prediction_indices": result.unmatched_pred_indices,
            }
            for threshold, result in report.matching_by_threshold.items()
        },
        "false_alarms": asdict(report.false_alarm_metrics),
        "delay": asdict(report.delay_summary),
        "pr_diagnostics": asdict(report.pr_diagnostics) if report.pr_diagnostics else None,
    }


def _metric_summary(values: Iterable[float]) -> dict[str, float | int | str]:
    data = sorted(float(value) for value in values)
    if not data:
        return {"count": 0, "mean": "N/A", "sd": "N/A", "median": "N/A", "iqr": "N/A"}
    q1 = data[math.floor((len(data) - 1) * 0.25)]
    q3 = data[math.ceil((len(data) - 1) * 0.75)]
    return {
        "count": len(data),
        "mean": statistics.mean(data),
        "sd": statistics.stdev(data) if len(data) > 1 else 0.0,
        "median": statistics.median(data),
        "iqr": q3 - q1,
    }


def _summarize(records: list[dict[str, Any]], dimension: str) -> list[dict[str, Any]]:
    groups: dict[tuple[str, str, str, str], list[dict[str, Any]]] = {}
    for record in records:
        key_value = record[dimension]
        key = (
            record["baseline"],
            record["mode"],
            record["spacecraft_id"],
            str(key_value),
        )
        groups.setdefault(key, []).append(record)

    summaries: list[dict[str, Any]] = []
    for (baseline, mode, spacecraft_id, key_value), rows in sorted(groups.items()):
        entry: dict[str, Any] = {
            "baseline": baseline,
            "mode": mode,
            "spacecraft_id": spacecraft_id,
            dimension: key_value,
            "aggregation": "macro mean across channel-run records; raw records retained",
            "record_count": len(rows),
            "channel_count": len({row["channel_id"] for row in rows}),
            "seeds": sorted({row["seed"] for row in rows}),
            "precision_recall_f1_by_iou": {},
            "micro_pooled_precision_recall_f1_by_iou": {},
        }
        for threshold in ("0.1", "0.3", "0.5"):
            entry["precision_recall_f1_by_iou"][threshold] = {
                metric: _metric_summary(
                    row["evaluation"]["iou_thresholds"][threshold][metric]
                    for row in rows
                    if isinstance(row["evaluation"]["iou_thresholds"][threshold][metric], (int, float))
                )
                for metric in ("precision_ev", "recall_ev", "f1_ev")
            }
            rows_by_seed: dict[int, list[dict[str, Any]]] = {}
            for row in rows:
                rows_by_seed.setdefault(row["seed"], []).append(row)
            per_seed: list[dict[str, Any]] = []
            for seed, seed_rows in sorted(rows_by_seed.items()):
                tp_ev = sum(
                    row["evaluation"]["iou_thresholds"][threshold]["tp_ev"]
                    for row in seed_rows
                )
                fp_ev = sum(
                    row["evaluation"]["iou_thresholds"][threshold]["fp_ev"]
                    for row in seed_rows
                )
                fn_ev = sum(
                    row["evaluation"]["iou_thresholds"][threshold]["fn_ev"]
                    for row in seed_rows
                )
                predicted_count = tp_ev + fp_ev
                ground_truth_count = tp_ev + fn_ev
                precision_ev: float | str = (
                    tp_ev / predicted_count if predicted_count else "N/A"
                )
                recall_ev: float | str = (
                    tp_ev / ground_truth_count if ground_truth_count else "N/A"
                )
                if precision_ev == "N/A" or recall_ev == "N/A":
                    f1_ev: float | str = "N/A"
                elif precision_ev == 0.0 and recall_ev == 0.0:
                    f1_ev = 0.0
                else:
                    f1_ev = 2.0 * precision_ev * recall_ev / (precision_ev + recall_ev)
                per_seed.append(
                    {
                        "seed": seed,
                        "tp_ev": tp_ev,
                        "fp_ev": fp_ev,
                        "fn_ev": fn_ev,
                        "precision_ev": precision_ev,
                        "recall_ev": recall_ev,
                        "f1_ev": f1_ev,
                    }
                )
            entry["micro_pooled_precision_recall_f1_by_iou"][threshold] = {
                "per_seed": per_seed,
                "seed_count": len(per_seed),
                "precision_ev": _metric_summary(
                    row["precision_ev"] for row in per_seed
                    if isinstance(row["precision_ev"], (int, float))
                ),
                "recall_ev": _metric_summary(
                    row["recall_ev"] for row in per_seed
                    if isinstance(row["recall_ev"], (int, float))
                ),
                "f1_ev": _metric_summary(
                    row["f1_ev"] for row in per_seed
                    if isinstance(row["f1_ev"], (int, float))
                ),
                "aggregation": "pool TP/FP/FN across channels within each seed, then summarize seed-level metrics",
            }
        entry["fa_rate_per_10000_normal_samples"] = _metric_summary(
            row["evaluation"]["false_alarms"]["fa_rate"]
            for row in rows
            if isinstance(row["evaluation"]["false_alarms"]["fa_rate"], (int, float))
        )
        delays = [
            delay
            for row in rows
            for delay in row["evaluation"]["delay"]["delays"]
            if isinstance(delay, (int, float))
        ]
        entry["causal_delay_samples"] = _metric_summary(delays)
        entry["runtime_seconds"] = _metric_summary(row["runtime_seconds"] for row in rows)
        summaries.append(entry)
    return summaries


def run_synthetic_baseline_benchmark(seed: int = 42) -> dict[str, Any]:
    """Run frozen baselines on the default authorized synthetic spacecraft.

    Quantile calibration support is reported for all approved alpha values. Since
    the MVP's train-cal slice is short, the benchmark uses Robust MAD-Z (secondary
    DEC-M3 comparison) for exploratory synthetic results and labels this choice.
    """
    spacecraft_config = default_spacecraft_config(seed=seed)
    dataset = SyntheticTelemetryEngine().generate(spacecraft_config)
    records: list[dict[str, Any]] = []
    split_manifest: dict[str, dict[str, int]] = {}

    repeat_counts = {
        BaselineName.UNIFORM_RANDOM: 30,
        BaselineName.ISOLATION_FOREST: 10,
    }
    for channel_id, channel in sorted(dataset.channels.items()):
        max_lag = 5
        max_window = 10
        split = split_chronological(
            len(channel.train_telemetry), p_max=max_lag, w_max=max_window
        )
        split_manifest[channel_id] = {
            "train_length": split.series_length,
            "fit_start": split.fit_start,
            "fit_end": split.fit_end,
            "purge_start": split.purge_start or 0,
            "purge_end": split.purge_end or 0,
            "cal_start": split.cal_start,
            "cal_end": split.cal_end,
            "n_fit": split.n_fit,
            "n_purge": split.n_purge,
            "n_cal": split.n_cal,
        }
        all_values = channel.train_telemetry + channel.test_telemetry
        all_commands = channel.train_commands + channel.test_commands

        for baseline in BaselineName:
            run_count = repeat_counts.get(baseline, 1)
            for run_index in range(run_count):
                run_seed = seed + run_index
                kwargs: dict[str, Any] = {}
                if baseline == BaselineName.RIDGE_ARX:
                    kwargs["commands"] = all_commands
                started = time.perf_counter()
                score_series = score_baseline(
                    BaselineConfig(
                        baseline,
                        seed=run_seed,
                        lag=max_lag,
                        window_size=max_window,
                    ),
                    all_values,
                    split.n_fit,
                    **kwargs,
                )
                scoring_runtime = time.perf_counter() - started

                calibration_scores = [
                    score
                    for score in score_series.scores[split.cal_start - 1 : split.cal_end]
                    if score is not None
                ]
                quantile_support = {
                    str(alpha): asdict(calibrate_quantile(calibration_scores, alpha))
                    for alpha in APPROVED_ALPHAS
                }
                mad_calibration = calibrate_mad_z(calibration_scores, MAD_Z)
                if baseline == BaselineName.UNIFORM_RANDOM:
                    # The null score distribution is known by construction; use
                    # its theoretical upper-tail operating point, not MAD-Z.
                    threshold = 1.0 - DEFAULT_ALPHA
                    calibration_record: dict[str, Any] = {
                        "method": "theoretical_uniform_upper_tail",
                        "threshold": threshold,
                        "alpha": DEFAULT_ALPHA,
                        "supported": True,
                        "note": "Known U(0,1) null score distribution; not learned from test data.",
                    }
                elif not mad_calibration.supported or mad_calibration.threshold is None:
                    raise RuntimeError(f"MAD-Z calibration unsupported for {channel_id}/{baseline}")
                else:
                    threshold = mad_calibration.threshold
                    calibration_record = asdict(mad_calibration)
                test_scores = score_series.scores[
                    len(channel.train_telemetry) : len(channel.train_telemetry) + len(channel.test_telemetry)
                ]
                alarms = [
                    score is not None and score >= threshold
                    for score in test_scores
                ]
                if baseline == BaselineName.CONSTANT_POSITIVE:
                    alarms = [True] * len(channel.test_telemetry)

                gt = tuple(
                    DiscreteInterval(interval.start, interval.end)
                    for interval in channel.ground_truth_intervals
                )
                mode_intervals = (
                    (EvaluationMode.RAW, _intervals_from_alarms(alarms, gap=0, causal=True)),
                    (EvaluationMode.CAUSAL, _intervals_from_alarms(alarms, gap=CAUSAL_GROUP_GAP, causal=True)),
                    (EvaluationMode.OFFLINE, _intervals_from_alarms(alarms, gap=CAUSAL_GROUP_GAP, causal=False)),
                )
                for mode, predictions in mode_intervals:
                    evaluation = evaluate_mode(
                        mode,
                        gt,
                        predictions,
                        len(channel.test_telemetry),
                    )
                    records.append(
                        {
                            "baseline": baseline.value,
                            "seed": run_seed,
                            "spacecraft_id": dataset.provenance.spacecraft_id,
                            "channel_id": channel_id,
                            "subsystem": channel.subsystem.value,
                            "mode": mode.value,
                            "calibration": calibration_record,
                            "quantile_support": quantile_support,
                            "evaluation": _mode_record(evaluation),
                            "ground_truth_intervals": [asdict(interval) for interval in gt],
                            "predicted_intervals": [asdict(interval) for interval in predictions],
                            "runtime_seconds": scoring_runtime,
                            "fit_samples": score_series.fit_sample_count,
                            "score_configuration": dict(score_series.parameters),
                        }
                    )

    experiment_config = {
        "seed": seed,
        "baselines": [name.value for name in BaselineName],
        "repeats": {name.value: count for name, count in repeat_counts.items()},
        "single_run_seed": seed,
        "fit_lag_max": 5,
        "fit_window_max": 10,
        "calibration_method": "robust_mad_z_secondary",
        "uniform_random_tail_alpha": DEFAULT_ALPHA,
        "mad_z": MAD_Z,
        "causal_offline_group_gap": CAUSAL_GROUP_GAP,
        "quantile_alpha_values": APPROVED_ALPHAS,
        "data_source": "SYNTHETIC_MVP",
    }
    repo_root = Path(__file__).resolve().parents[2]
    revision_result = subprocess.run(
        ["git", "rev-parse", "HEAD"],
        cwd=repo_root,
        check=False,
        capture_output=True,
        text=True,
    )
    status_result = subprocess.run(
        ["git", "status", "--porcelain"],
        cwd=repo_root,
        check=False,
        capture_output=True,
        text=True,
    )
    source_paths = sorted(
        [repo_root / "backend/indices.py"]
        + [
            path
            for package in ("backend/baselines", "backend/evaluation", "backend/preprocessing", "backend/synthetic")
            for path in (repo_root / package).glob("*.py")
        ]
    )
    code_digest = hashlib.sha256()
    for path in source_paths:
        code_digest.update(path.relative_to(repo_root).as_posix().encode("utf-8"))
        code_digest.update(path.read_bytes())
    code_fingerprint = code_digest.hexdigest()
    identity = {
        "configuration": experiment_config,
        "generator_version": dataset.provenance.generator_version,
        "code_fingerprint": code_fingerprint,
    }
    experiment_id = hashlib.sha256(
        json.dumps(identity, sort_keys=True).encode("utf-8")
    ).hexdigest()[:16]
    return {
        "experiment_id": f"SYNTH-{experiment_id}",
        "status": "COMPLETED_SYNTHETIC_ONLY",
        "provenance": asdict(dataset.provenance),
        "configuration": experiment_config,
        "split_manifest": split_manifest,
        "methodology_notes": [
            "Synthetic data only; no NASA/SMAP/MSL dataset is involved.",
            "Robust MAD-Z is used only as DEC-M3's secondary comparison because the default train-cal slices do not support the approved empirical tail quantiles.",
            "B0a uses its known U(0,1) score distribution at the configured upper-tail alpha=0.005 operating point; MAD-Z is not appropriate for this sanity baseline.",
            "Causal/offline synthetic gap grouping uses configured g_max=2 for this exploratory run; no real-data benchmark claim is made.",
            "PR-AUC and VUS-PR are omitted because their approved estimators are unspecified in the frozen documents.",
        ],
        "records": records,
        "overall_summary": _summarize(records, "spacecraft_id"),
        "per_channel_summary": _summarize(records, "channel_id"),
        "per_subsystem_summary": _summarize(records, "subsystem"),
        "environment": {
            "python": sys.version.split()[0],
            "platform": platform.platform(),
            "git_revision": revision_result.stdout.strip() if revision_result.returncode == 0 else "unknown",
            "working_tree_dirty": bool(status_result.stdout.strip()) if status_result.returncode == 0 else None,
            "code_fingerprint_sha256": code_fingerprint,
            "fingerprinted_packages": ["backend/indices.py", "backend/baselines", "backend/evaluation", "backend/preprocessing", "backend/synthetic"],
        },
    }
