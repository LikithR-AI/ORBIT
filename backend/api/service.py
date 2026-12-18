"""Service layer orchestrating the ORBIT Synthetic-Data MVP pipeline."""

from __future__ import annotations

import dataclasses
import hashlib
import json
import threading
from typing import Any

from backend.api.models import AnalysisRequest, ApiError
from backend.api.schemas import to_json_compatible
from backend.detection import (
    BaseDetector,
    CausalChangeDetector,
    RobustMadDetector,
    StatisticalThresholdDetector,
)
from backend.health import SubsystemHealthAssessor
from backend.incidents import IncidentEngine, IncidentGroupingConfig
from backend.preprocessing import PreprocessingPipeline
from backend.reasoning import IncidentReasoningEngine
from backend.synthetic import (
    SpacecraftConfig,
    SyntheticTelemetryEngine,
    default_spacecraft_config,
)

API_VERSION = "v1"


class OrbitApiService:
    """Executes the synthetic telemetry pipeline and stores results in memory."""

    def __init__(self) -> None:
        self._engine = SyntheticTelemetryEngine()
        self._pipeline = PreprocessingPipeline()
        self._assessor = SubsystemHealthAssessor()
        self._reasoner = IncidentReasoningEngine()
        self._runs: dict[str, dict[str, Any]] = {}
        self._telemetry: dict[str, dict[str, dict[str, Any]]] = {}
        self._runs_lock = threading.Lock()

    def get_health(self) -> dict[str, Any]:
        """Return API availability and service metadata."""
        return {
            "status": "ok",
            "service": "orbit-synthetic-mvp-api",
            "api_version": API_VERSION,
            "is_synthetic": True,
            "storage_mode": "in_memory_non_persistent",
        }

    def get_api_info(self) -> dict[str, Any]:
        """Return API version and available endpoints."""
        return {
            "api_version": API_VERSION,
            "endpoints": [
                "GET /health",
                "GET /api/v1",
                "GET /api/v1/spacecraft",
                "GET /api/v1/spacecraft/{spacecraft_id}/channels",
                "GET /api/v1/spacecraft/{spacecraft_id}/channels/{channel_id}/telemetry",
                "GET /api/v1/spacecraft/{spacecraft_id}/incidents",
                "GET /api/v1/spacecraft/{spacecraft_id}/health",
                "GET /api/v1/spacecraft/{spacecraft_id}/reasoning",
                "GET /api/v1/spacecraft/{spacecraft_id}/reports",
                "POST /api/v1/analysis/run",
                "GET /api/v1/analysis/{run_id}",
            ],
            "is_synthetic": True,
        }

    def list_spacecraft(self) -> dict[str, Any]:
        """Return synthetic spacecraft configuration summary (no real mission claims)."""
        cfg = default_spacecraft_config(seed=42)
        return {
            "is_synthetic": True,
            "nasa_smap_msl_compatible": False,
            "note": "Synthetic-MVP spacecraft models only; no real spacecraft connectivity.",
            "spacecraft": [
                {
                    "spacecraft_id": cfg.spacecraft_id,
                    "subsystems": sorted({ch.subsystem.value for ch in cfg.channels}),
                    "channels": [
                        {
                            "channel_id": ch.channel_id,
                            "subsystem": ch.subsystem.value,
                            "unit": ch.unit,
                            "sampling_interval_s": ch.sampling_interval_s,
                        }
                        for ch in cfg.channels
                    ],
                }
            ],
        }

    def get_spacecraft(self, spacecraft_id: str) -> dict[str, Any]:
        """Return one spacecraft from the synthetic fleet registry."""
        fleet = self.list_spacecraft()["spacecraft"]
        for spacecraft in fleet:
            if spacecraft["spacecraft_id"] == spacecraft_id:
                return spacecraft
        raise ApiError(404, "SPACECRAFT_NOT_FOUND", f"Spacecraft '{spacecraft_id}' was not found.")

    def get_workspace_analysis(self, spacecraft_id: str) -> dict[str, Any]:
        """Return the deterministic default analysis used by workspace read models."""
        self.get_spacecraft(spacecraft_id)
        req = AnalysisRequest(spacecraft_id=spacecraft_id)
        run_id = self._deterministic_run_id(req)
        with self._runs_lock:
            existing = self._runs.get(run_id)
        return existing if existing is not None else self.run_analysis(req)

    def get_workspace_channels(self, spacecraft_id: str) -> dict[str, Any]:
        """Return channel metadata in the resource shape used by the dashboard."""
        result = self.get_workspace_analysis(spacecraft_id)
        channels = [
            {
                "id": channel_id,
                "name": channel_id,
                "subsystem": metadata["subsystem"],
                "unit": metadata["unit"],
                "description": f"Synthetic {metadata['subsystem']} telemetry channel.",
                "sampling_interval_s": metadata["sampling_interval_s"],
                "sample_count": metadata["test_length"],
            }
            for channel_id, metadata in result["telemetry_metadata"]["channels"].items()
        ]
        return {"spacecraft_id": spacecraft_id, "is_synthetic": True, "channels": channels}

    def get_workspace_telemetry(self, spacecraft_id: str, channel_id: str) -> dict[str, Any]:
        """Return one channel's telemetry with detector intervals for visualization."""
        result = self.get_workspace_analysis(spacecraft_id)
        telemetry = self.get_channel_telemetry(result["run_id"], channel_id)
        detections = [
            detection
            for detection in result["detection_summary"]["detections"]
            if detection.get("channel_id") == channel_id
        ]
        intervals = [
            {
                "start_index": detection["start"],
                "end_index": detection["end"],
                "detector": detection.get("method"),
                "label": detection.get("severity"),
            }
            for detection in detections
        ]
        metadata = result["telemetry_metadata"]["channels"][channel_id]
        return {
            "telemetry": {
                "channel_id": channel_id,
                "unit": telemetry["unit"],
                "original": telemetry["original_telemetry"],
                "normalized": telemetry["normalized_telemetry"],
                "indices": telemetry["sample_indices"],
                "normalization": {
                    "method": result["provenance"].get("normalization_method", "train_only"),
                    "parameters": metadata["normalization_params"],
                },
                "anomaly_intervals": intervals,
                "provenance": "synthetic",
                "is_synthetic": True,
            }
        }

    def get_workspace_incidents(self, spacecraft_id: str) -> dict[str, Any]:
        """Return correlated incidents for a spacecraft workspace."""
        result = self.get_workspace_analysis(spacecraft_id)
        return {
            "spacecraft_id": spacecraft_id,
            "is_synthetic": True,
            "incidents": result["incidents"],
        }

    def get_workspace_health(self, spacecraft_id: str) -> dict[str, Any]:
        """Return health statuses and explicit reasons for a spacecraft workspace."""
        result = self.get_workspace_analysis(spacecraft_id)
        report = result["subsystem_health"]
        subsystems = {
            subsystem: {
                "status": item["status"],
                "reasons": [item["explanation"]],
                "explanation": item["explanation"],
            }
            for subsystem, item in report["subsystems"].items()
        }
        return {
            "health": {
                "overall": {
                    "status": report["overall_status"],
                    "reasons": [report["assessment_note"]],
                },
                "subsystems": subsystems,
                "evaluated_at": None,
            },
            "spacecraft_id": spacecraft_id,
            "is_synthetic": True,
        }

    def get_workspace_reasoning(self, spacecraft_id: str) -> dict[str, Any]:
        """Return a dashboard-friendly projection of evidence-grounded reasoning."""
        result = self.get_workspace_analysis(spacecraft_id)
        report = result["reasoning"]
        patterns: list[dict[str, Any]] = []
        channel_patterns: list[dict[str, Any]] = []
        supporting_detections: list[dict[str, Any]] = []
        suggested_investigations: list[dict[str, Any]] = []
        limitations: list[str] = []
        strengths = {"INSUFFICIENT": 0, "LOW": 1, "MODERATE": 2, "STRONG": 3}
        best_strength = "INSUFFICIENT"

        for explanation in report["incident_explanations"]:
            strength = explanation.get("evidence_strength", "INSUFFICIENT")
            if strengths.get(strength, 0) > strengths[best_strength]:
                best_strength = strength
            for pattern in explanation["observed_patterns"]:
                patterns.append(
                    {
                        "name": pattern,
                        "description": explanation["summary"],
                        "evidence_strength": strength,
                        "channels": explanation["affected_channels"],
                    }
                )
            for channel, channel_pattern_list in explanation["channel_patterns"].items():
                for pattern in channel_pattern_list:
                    channel_patterns.append(
                        {
                            "channel": channel,
                            "pattern": pattern,
                            "description": explanation["summary"],
                        }
                    )
            for detection in explanation["supporting_evidence"]:
                supporting_detections.append(
                    {
                        "detector": detection.get("method"),
                        "channel": detection.get("channel_id"),
                        "start_index": detection.get("start"),
                        "end_index": detection.get("end"),
                        "description": (
                            f"Detected {detection.get('severity', 'unspecified')} anomaly "
                            f"with score {detection.get('score', 'n/a')}."
                        ),
                    }
                )
            for investigation in explanation["recommended_investigations"]:
                suggested_investigations.append(
                    {
                        "title": investigation,
                        "rationale": explanation["summary"],
                        "subsystem": ", ".join(explanation["affected_subsystems"]),
                    }
                )
            limitations.extend(explanation["uncertainty_notes"])

        return {
            "reasoning": {
                "engine": {
                    "name": "ORBIT Evidence-Grounded Incident Reasoning",
                    "type": "deterministic, rule-based",
                    "version": "synthetic-mvp",
                },
                "patterns": patterns,
                "channel_patterns": channel_patterns,
                "supporting_detections": supporting_detections,
                "evidence_strength": best_strength,
                "limitations": limitations or [report["disclaimer"]],
                "suggested_investigations": suggested_investigations,
            },
            "spacecraft_id": spacecraft_id,
            "is_synthetic": True,
            "disclaimer": report["disclaimer"],
        }

    def get_workspace_reports(self, spacecraft_id: str) -> dict[str, Any]:
        """Return a derived, explicitly synthetic engineering report."""
        result = self.get_workspace_analysis(spacecraft_id)
        report = result["reasoning"]
        content = "\n".join(
            [
                f"# ORBIT Synthetic-MVP Analysis Report — {spacecraft_id}",
                "",
                "This report is derived from deterministic synthetic telemetry. It is not an empirical NASA benchmark or a spacecraft command product.",
                "",
                "## Summary",
                report["overall_summary"],
                "",
                "## Limitations",
                *[f"- {note}" for explanation in report["incident_explanations"] for note in explanation["uncertainty_notes"]],
                "",
                "## Provenance",
                f"Run: {result['run_id']}",
                f"Generator: {result['provenance']['generator_version']}",
                f"Seed: {result['provenance']['seed']}",
            ]
        )
        return {
            "spacecraft_id": spacecraft_id,
            "is_synthetic": True,
            "reports": [
                {
                    "id": f"{result['run_id']}-REPORT",
                    "title": f"Synthetic-MVP Analysis Report — {spacecraft_id}",
                    "created_at": None,
                    "summary": report["overall_summary"],
                    "format": "text/markdown",
                    "url": None,
                    "content": content,
                }
            ],
        }

    def run_analysis(self, req: AnalysisRequest) -> dict[str, Any]:
        """Execute the 6-stage synthetic pipeline and return a JSON-safe result."""
        run_id = self._deterministic_run_id(req)
        cfg = self._build_spacecraft_config(req)

        # 1. Synthetic telemetry generation
        raw_ds = self._engine.generate(cfg)
        # 2. Validation & preprocessing (train-only normalization)
        prep_ds = self._pipeline.fit_transform(raw_ds, method=req.normalization_method)
        # 3. Anomaly detection (never accesses ground_truth_intervals)
        detector = self._select_detector(req.detector_method)
        det_report = detector.detect(prep_ds)
        # 4. Incident grouping & correlation
        inc_reports = IncidentEngine(IncidentGroupingConfig(temporal_gap=req.temporal_gap)).group(
            [det_report]
        )
        inc_report = inc_reports[0]
        # 5. Subsystem health assessment
        health_report = self._assessor.assess(prep_ds, inc_report)
        # 6. Evidence-grounded incident reasoning
        reasoning_report = self._reasoner.reason(inc_report, health_report)

        result: dict[str, Any] = {
            "run_id": run_id,
            "api_version": API_VERSION,
            "is_synthetic": True,
            "disclaimer": reasoning_report.disclaimer,
            "storage_note": "Results are stored in memory and do not persist across server restarts.",
            "provenance": to_json_compatible(raw_ds.provenance),
            "telemetry_metadata": {
                "spacecraft_id": req.spacecraft_id,
                "channel_count": len(prep_ds.channels),
                "channels": {
                    ch_id: {
                        "subsystem": ch.subsystem.value,
                        "unit": ch.unit,
                        "sampling_interval_s": ch.sampling_interval_s,
                        "train_length": len(ch.train_normalized),
                        "test_length": len(ch.test_normalized),
                        "normalization_params": to_json_compatible(ch.normalization_params),
                    }
                    for ch_id, ch in prep_ds.channels.items()
                },
            },
            "detection_summary": {
                "method": det_report.method,
                "detection_count": len(det_report.detections),
                "detections": to_json_compatible(det_report.detections),
            },
            "incidents": to_json_compatible(inc_report.incidents),
            "subsystem_health": to_json_compatible(health_report),
            "reasoning": to_json_compatible(reasoning_report),
        }
        telemetry_bundle = {
            ch_id: {
                "run_id": run_id,
                "channel_id": ch_id,
                "subsystem": ch.subsystem.value,
                "unit": ch.unit,
                "sampling_interval_s": ch.sampling_interval_s,
                "sample_indices": list(range(1, len(ch.test_normalized) + 1)),
                "original_telemetry": list(raw_ds.channels[ch_id].test_telemetry),
                "normalized_telemetry": list(ch.test_normalized),
                "provenance": to_json_compatible(raw_ds.provenance),
                "is_synthetic": True,
            }
            for ch_id, ch in prep_ds.channels.items()
        }

        with self._runs_lock:
            self._runs[run_id] = result
            self._telemetry[run_id] = telemetry_bundle
        return result

    def get_analysis(self, run_id: str) -> dict[str, Any]:
        """Retrieve a previously executed analysis result by run_id."""
        with self._runs_lock:
            if run_id not in self._runs:
                raise ApiError(404, "RUN_NOT_FOUND", f"Analysis run '{run_id}' was not found.")
            return self._runs[run_id]

    def get_channel_telemetry(self, run_id: str, channel_id: str) -> dict[str, Any]:
        """Retrieve original and normalized test telemetry for a channel in a run."""
        with self._runs_lock:
            if run_id not in self._telemetry:
                raise ApiError(404, "RUN_NOT_FOUND", f"Analysis run '{run_id}' was not found.")
            if channel_id not in self._telemetry[run_id]:
                raise ApiError(
                    404,
                    "CHANNEL_NOT_FOUND",
                    f"Channel '{channel_id}' not found in run '{run_id}'.",
                )
            return self._telemetry[run_id][channel_id]

    @staticmethod
    def _build_spacecraft_config(req: AnalysisRequest) -> SpacecraftConfig:
        base = default_spacecraft_config(seed=req.seed)
        channels = tuple(
            dataclasses.replace(
                ch,
                train_length=req.train_length,
                test_length=req.test_length,
            )
            for ch in base.channels
        )
        anomalies = (
            tuple(
                a for a in base.anomalies if a.end <= req.test_length
            )
            if req.enable_anomalies
            else ()
        )
        return SpacecraftConfig(
            spacecraft_id=req.spacecraft_id,
            seed=req.seed,
            channels=channels,
            anomalies=anomalies,
        )

    @staticmethod
    def _select_detector(method: str) -> BaseDetector:
        if method == "robust_mad":
            return RobustMadDetector()
        if method == "statistical_threshold":
            return StatisticalThresholdDetector()
        if method == "causal_change":
            return CausalChangeDetector()
        raise ApiError(400, "INVALID_PARAMETER", f"Unsupported detector_method: {method}")

    @staticmethod
    def _deterministic_run_id(req: AnalysisRequest) -> str:
        payload = json.dumps(dataclasses.asdict(req), sort_keys=True)
        digest = hashlib.sha256(payload.encode("utf-8")).hexdigest()[:12]
        return f"RUN-{digest}"
