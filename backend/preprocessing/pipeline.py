"""Reusable train-only normalization and preprocessing pipeline."""

from __future__ import annotations

import statistics
from typing import Literal

from backend.preprocessing.models import (
    NormalizationParams,
    PreprocessedChannel,
    PreprocessedDataset,
    ValidationReport,
)
from backend.preprocessing.validator import TelemetryValidator
from backend.synthetic.models import ChannelDataset, SyntheticDataset


class PreprocessingPipeline:
    """Validates and normalizes telemetry using train-only fitted parameters."""

    def __init__(self, validator: TelemetryValidator | None = None) -> None:
        self._validator = validator or TelemetryValidator()

    def fit_transform(
        self,
        dataset: SyntheticDataset,
        method: Literal["robust_mad_z", "zscore"] = "robust_mad_z",
    ) -> PreprocessedDataset:
        """Validate dataset, fit normalization on train_telemetry only, and transform train/test."""
        report: ValidationReport = self._validator.validate(dataset)
        if not report.is_valid:
            raise ValueError(
                f"Dataset failed validation and cannot be normalized: {'; '.join(report.errors)}"
            )

        preprocessed_channels: dict[str, PreprocessedChannel] = {}
        log: list[str] = [
            f"validation_passed:channels={len(dataset.channels)}",
            f"normalization_method:{method}:fit_scope=train_telemetry_only",
        ]

        for ch_id, ch in dataset.channels.items():
            ch_res = report.channel_results[ch_id]
            if not ch_res.usable:
                raise ValueError(f"Channel '{ch_id}' is marked unusable and cannot be normalized.")

            params = self._fit_channel_params(ch.train_telemetry, method)
            ch_warnings = list(ch_res.warnings)
            if params.zero_scale_fallback:
                ch_warnings.append(
                    f"Zero-scale fallback (scale=1.0) applied for constant channel '{ch_id}'."
                )
                log.append(f"warning:zero_scale_fallback:channel={ch_id}")

            train_norm = self._transform_series(ch.train_telemetry, params)
            test_norm = self._transform_series(ch.test_telemetry, params)

            preprocessed_channels[ch_id] = PreprocessedChannel(
                channel_id=ch.channel_id,
                subsystem=ch.subsystem,
                unit=ch.unit,
                sampling_interval_s=ch.sampling_interval_s,
                train_normalized=train_norm,
                test_normalized=test_norm,
                train_commands=ch.train_commands,
                test_commands=ch.test_commands,
                normalization_params=params,
                ground_truth_intervals=ch.ground_truth_intervals,
                warnings=tuple(ch_warnings),
            )

        return PreprocessedDataset(
            provenance=dataset.provenance,
            validation_report=report,
            channels=preprocessed_channels,
            transformation_log=tuple(log),
        )

    @staticmethod
    def _fit_channel_params(
        train_telemetry: tuple[float, ...],
        method: Literal["robust_mad_z", "zscore"],
    ) -> NormalizationParams:
        """Fit normalization parameters exclusively on train_telemetry."""
        if method == "robust_mad_z":
            center = statistics.median(train_telemetry)
            mad = statistics.median(abs(v - center) for v in train_telemetry)
            raw_scale = 1.4826 * mad
        elif method == "zscore":
            center = statistics.fmean(train_telemetry)
            raw_scale = statistics.pstdev(train_telemetry)
        else:
            raise ValueError(f"Unsupported normalization method: {method!r}")

        zero_fallback = raw_scale == 0.0
        scale = 1.0 if zero_fallback else raw_scale
        return NormalizationParams(
            method=method,
            center=center,
            scale=scale,
            zero_scale_fallback=zero_fallback,
        )

    @staticmethod
    def _transform_series(
        values: tuple[float, ...],
        params: NormalizationParams,
    ) -> tuple[float, ...]:
        """Transform a telemetry sequence using previously fitted parameters."""
        return tuple((v - params.center) / params.scale for v in values)
