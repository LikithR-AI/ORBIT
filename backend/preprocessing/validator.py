"""Telemetry input schema, integrity, and statistical validator."""

from __future__ import annotations

import math
import statistics

from backend.preprocessing.models import (
    ChannelStats,
    ChannelValidationResult,
    ValidationReport,
)
from backend.synthetic.models import ChannelDataset, Subsystem, SyntheticDataset


class TelemetryValidator:
    """Validates SyntheticDataset schema, finite values, commands, and bounds."""

    def validate(self, dataset: SyntheticDataset) -> ValidationReport:
        """Validate all channels and provenance in a SyntheticDataset."""
        top_errors: list[str] = []
        top_warnings: list[str] = []

        if not dataset.provenance.spacecraft_id:
            top_errors.append("Missing spacecraft_id in provenance.")
        if not dataset.channels:
            top_errors.append("Dataset contains no channels.")

        channel_results: dict[str, ChannelValidationResult] = {}
        for key, ch in dataset.channels.items():
            res = self._validate_channel(key, ch)
            channel_results[key] = res
            if not res.is_valid:
                top_errors.extend(f"[{key}] {e}" for e in res.errors)
            top_warnings.extend(f"[{key}] {w}" for w in res.warnings)

        is_valid = len(top_errors) == 0 and all(r.is_valid for r in channel_results.values())
        return ValidationReport(
            is_valid=is_valid,
            provenance=dataset.provenance,
            channel_results=channel_results,
            errors=tuple(top_errors),
            warnings=tuple(top_warnings),
        )

    def _validate_channel(self, key: str, ch: ChannelDataset) -> ChannelValidationResult:
        errors: list[str] = []
        warnings: list[str] = []

        if ch.channel_id != key:
            errors.append(f"Channel key '{key}' does not match channel_id '{ch.channel_id}'.")
        if not isinstance(ch.subsystem, Subsystem):
            errors.append(f"Invalid subsystem: {ch.subsystem!r}.")
        if not ch.unit:
            errors.append("Channel unit must be non-empty.")
        if not math.isfinite(ch.sampling_interval_s) or ch.sampling_interval_s <= 0.0:
            errors.append(f"Invalid sampling_interval_s: {ch.sampling_interval_s!r}.")

        if len(ch.train_telemetry) == 0:
            errors.append("train_telemetry is empty.")
        if len(ch.test_telemetry) == 0:
            errors.append("test_telemetry is empty.")
        if len(ch.train_telemetry) != len(ch.train_commands):
            errors.append(
                f"train length mismatch: telemetry={len(ch.train_telemetry)} vs commands={len(ch.train_commands)}."
            )
        if len(ch.test_telemetry) != len(ch.test_commands):
            errors.append(
                f"test length mismatch: telemetry={len(ch.test_telemetry)} vs commands={len(ch.test_commands)}."
            )

        train_invalid = self._count_invalid_floats(ch.train_telemetry)
        test_invalid = self._count_invalid_floats(ch.test_telemetry)
        if train_invalid > 0:
            errors.append(f"train_telemetry contains {train_invalid} invalid (None/NaN/Inf) value(s).")
        if test_invalid > 0:
            errors.append(f"test_telemetry contains {test_invalid} invalid (None/NaN/Inf) value(s).")

        cmd_invalid = self._count_invalid_commands(ch.train_commands) + self._count_invalid_commands(
            ch.test_commands
        )
        if cmd_invalid > 0:
            errors.append(f"Commands contain {cmd_invalid} non-binary value(s); expected {{0, 1}}.")

        if ch.train_commands and ch.test_commands:
            if len(ch.train_commands[0]) != len(ch.test_commands[0]):
                errors.append(
                    f"Command width mismatch: train={len(ch.train_commands[0])} vs test={len(ch.test_commands[0])}."
                )

        test_len = len(ch.test_telemetry)
        for gt in ch.ground_truth_intervals:
            if gt.start < 1 or gt.end < gt.start or gt.end > test_len:
                errors.append(
                    f"GroundTruthInterval [{gt.start}, {gt.end}] out of bounds for test_length={test_len}."
                )

        train_stats = self._compute_stats(ch.train_telemetry) if train_invalid == 0 and ch.train_telemetry else None
        test_stats = self._compute_stats(ch.test_telemetry) if test_invalid == 0 and ch.test_telemetry else None

        if train_stats is not None and train_stats.std == 0.0:
            warnings.append("Constant train_telemetry (std=0.0); channel has zero variance.")

        is_valid = len(errors) == 0
        usable = is_valid and train_invalid == 0 and test_invalid == 0
        return ChannelValidationResult(
            channel_id=ch.channel_id,
            is_valid=is_valid,
            usable=usable,
            train_invalid_count=train_invalid,
            test_invalid_count=test_invalid,
            command_invalid_count=cmd_invalid,
            errors=tuple(errors),
            warnings=tuple(warnings),
            train_stats=train_stats,
            test_stats=test_stats,
        )

    @staticmethod
    def _count_invalid_floats(values: tuple[float, ...]) -> int:
        count = 0
        for v in values:
            if v is None or not isinstance(v, (int, float)) or not math.isfinite(v):
                count += 1
        return count

    @staticmethod
    def _count_invalid_commands(commands: tuple[tuple[int, ...], ...]) -> int:
        count = 0
        for row in commands:
            for val in row:
                if val not in (0, 1) or isinstance(val, bool):
                    count += 1
        return count

    @staticmethod
    def _compute_stats(values: tuple[float, ...]) -> ChannelStats:
        n = len(values)
        mean_val = statistics.fmean(values)
        std_val = statistics.pstdev(values) if n > 0 else 0.0
        med_val = statistics.median(values)
        abs_devs = [abs(v - med_val) for v in values]
        mad_val = statistics.median(abs_devs)
        return ChannelStats(
            count=n,
            min_val=min(values),
            max_val=max(values),
            mean=mean_val,
            std=std_val,
            median=med_val,
            mad=mad_val,
        )
