"""Service layer orchestrating the ORBIT Synthetic-Data MVP pipeline."""

from __future__ import annotations

import dataclasses
import hashlib
import json
import threading
from typing import Any

from backend.assistant import OrbitAssistant
from backend.auth import AuthService
from backend.api.models import (
    AnalysisRequest,
    ApiError,
    MLExperimentRequest,
    SatelliteRegistrationRequest,
)
from backend.api.schemas import to_json_compatible
from backend.knowledge import SpacecraftKnowledgeRegistry
from backend.detection import (
    BaseDetector,
    CausalChangeDetector,
    NeuralClassifierDetector,
    RobustMadDetector,
    StatisticalThresholdDetector,
)
from backend.health import SubsystemHealthAssessor
from backend.incidents import IncidentEngine, IncidentGroupingConfig
from backend.ml import run_full_synthetic_experiment
from backend.preprocessing import PreprocessingPipeline
from backend.reasoning import IncidentReasoningEngine
from backend.spacecraft import synthetic_fleet_configs
from backend.satellites import SatelliteProfile, SatelliteRegistry
from backend.synthetic import SpacecraftConfig, SyntheticTelemetryEngine
from backend.storage import OrbitDatabase

API_VERSION = "v1"


class OrbitApiService:
    """Executes the synthetic telemetry pipeline with persisted operator metadata."""

    def __init__(self, db_path: str | None = None) -> None:
        self._fleet = synthetic_fleet_configs(seed=42)
        self._fleet_by_id = {entry.spacecraft_id: entry for entry in self._fleet}
        self._knowledge = SpacecraftKnowledgeRegistry.from_synthetic_configs(self._fleet)
        self._engine = SyntheticTelemetryEngine()
        self._pipeline = PreprocessingPipeline()
        self._assessor = SubsystemHealthAssessor()
        self._reasoner = IncidentReasoningEngine()
        self._runs: dict[str, dict[str, Any]] = {}
        self._telemetry: dict[str, dict[str, dict[str, Any]]] = {}
        self._runs_lock = threading.Lock()
        self._assistant = OrbitAssistant(self, self._knowledge)
        self._ml_experiments: dict[str, dict[str, Any]] = {}
        # Direct service instances use an isolated store for tests. The HTTP
        # server passes ORBIT_DB_PATH so deployed runs persist their catalog.
        self._database = OrbitDatabase(db_path if db_path is not None else ":memory:")
        self._auth = AuthService(self._database)
        self._satellites = SatelliteRegistry(self._database)

    def register_user(self, username: str, password: str) -> dict[str, str]:
        try:
            return self._auth.register(username, password)
        except ValueError as exc:
            raise ApiError(400, "AUTH_REGISTRATION_FAILED", str(exc)) from exc

    def login_user(self, username: str, password: str) -> dict[str, str]:
        try:
            return self._auth.login(username, password)
        except ValueError as exc:
            raise ApiError(401, "AUTH_FAILED", str(exc)) from exc

    def authenticate_token(self, token: str | None) -> dict[str, Any] | None:
        return self._auth.validate_token(token)

    def logout_user(self, token: str | None) -> None:
        self._auth.revoke(token)

    def get_health(self) -> dict[str, Any]:
        """Return API availability and service metadata."""
        return {
            "status": "ok",
            "service": "orbit-synthetic-mvp-api",
            "api_version": API_VERSION,
            "is_synthetic": True,
            "storage_mode": self._database.storage_mode,
        }

    def get_api_info(self) -> dict[str, Any]:
        """Return API version and available endpoints."""
        return {
            "api_version": API_VERSION,
            "endpoints": [
                "GET /health",
                "GET /api/v1",
                "GET /api/v1/spacecraft",
                "POST /api/v1/spacecraft",
                "POST /api/v1/auth/register",
                "POST /api/v1/auth/login",
                "POST /api/v1/auth/logout",
                "GET /api/v1/fleet/summary",
                "GET /api/v1/spacecraft/{spacecraft_id}/channels",
                "GET /api/v1/spacecraft/{spacecraft_id}/knowledge",
                "GET /api/v1/spacecraft/{spacecraft_id}/channels/{channel_id}/telemetry",
                "GET /api/v1/spacecraft/{spacecraft_id}/incidents",
                "GET /api/v1/spacecraft/{spacecraft_id}/health",
                "GET /api/v1/spacecraft/{spacecraft_id}/reasoning",
                "GET /api/v1/spacecraft/{spacecraft_id}/reports",
                "POST /api/v1/analysis/run",
                "POST /api/v1/assistant/query",
                "POST /api/v1/ml/experiment/run",
                "GET /api/v1/ml/experiment/{experiment_id}",
                "GET /api/v1/analysis/{run_id}",
            ],
            "is_synthetic": True,
        }

    def list_spacecraft(self) -> dict[str, Any]:
        """Return synthetic fleet members plus operator-supplied satellite profiles."""
        synthetic = [
            {
                "spacecraft_id": entry.spacecraft_id,
                "name": entry.display_name,
                "mission": None,
                "description": entry.profile_label,
                "operator": None,
                "spacecraft_type": None,
                "provenance": "synthetic",
                "profile_label": entry.profile_label,
                "analysis_available": True,
                "subsystems": sorted({ch.subsystem.value for ch in entry.config.channels}),
                "channels": [
                    {
                        "channel_id": ch.channel_id,
                        "subsystem": ch.subsystem.value,
                        "unit": ch.unit,
                        "sampling_interval_s": ch.sampling_interval_s,
                    }
                    for ch in entry.config.channels
                ],
            }
            for entry in self._fleet
        ]
        operator_supplied = []
        for profile in self._satellites.list():
            payload = SatelliteRegistry.to_api(profile)
            payload["profile_label"] = "operator-supplied metadata"
            payload["subsystems"] = sorted(
                {channel.subsystem for channel in profile.channels if channel.subsystem}
            )
            operator_supplied.append(payload)
        return {
            "is_synthetic": not operator_supplied,
            "nasa_smap_msl_compatible": False,
            "note": "Synthetic vehicles have generated telemetry. Operator-supplied profiles contain metadata only until a telemetry adapter is connected.",
            "spacecraft": synthetic + operator_supplied,
        }

    def register_spacecraft(self, req: SatelliteRegistrationRequest) -> dict[str, Any]:
        """Register operator-supplied metadata; this does not ingest telemetry."""
        if req.profile.spacecraft_id in self._fleet_by_id:
            raise ApiError(409, "SPACECRAFT_EXISTS", "That spacecraft ID is reserved by the synthetic fleet.")
        try:
            profile = self._satellites.register(req.profile)
        except ValueError as exc:
            raise ApiError(409, "SPACECRAFT_EXISTS", str(exc)) from exc
        payload = SatelliteRegistry.to_api(profile)
        payload["registration_status"] = "REGISTERED_METADATA_ONLY"
        payload["note"] = "Telemetry is not connected. Add an approved ingestion adapter before running analysis."
        return payload

    def get_spacecraft(self, spacecraft_id: str) -> dict[str, Any]:
        """Return one spacecraft from the synthetic fleet registry."""
        fleet = self.list_spacecraft()["spacecraft"]
        for spacecraft in fleet:
            if spacecraft["spacecraft_id"] == spacecraft_id:
                return spacecraft
        raise ApiError(404, "SPACECRAFT_NOT_FOUND", f"Spacecraft '{spacecraft_id}' was not found.")

    def get_spacecraft_knowledge(self, spacecraft_id: str) -> dict[str, Any]:
        """Return configured spacecraft facts with their source references."""
        profile = self._knowledge.get_profile(spacecraft_id)
        operator_profile = self._satellites.get(spacecraft_id)
        if operator_profile is not None:
            facts = [
                {"entity_type": "spacecraft", "entity_id": operator_profile.spacecraft_id, "field": field, "value": value, "source_id": "operator-supplied-registration"}
                for field, value in (
                    ("name", operator_profile.name),
                    ("operator", operator_profile.operator),
                    ("mission", operator_profile.mission),
                    ("spacecraft_type", operator_profile.spacecraft_type),
                    ("description", operator_profile.description),
                )
                if value is not None
            ]
            return {
                "spacecraft_id": operator_profile.spacecraft_id,
                "name": operator_profile.name,
                "mission": operator_profile.mission,
                "spacecraft_type": operator_profile.spacecraft_type,
                "sources": [{"source_id": "operator-supplied-registration", "kind": "operator_supplied", "reference": "local registry"}],
                "subsystem_ids": sorted({channel.subsystem for channel in operator_profile.channels if channel.subsystem}),
                "channel_ids": [channel.channel_id for channel in operator_profile.channels],
                "facts": facts,
                "is_synthetic": False,
                "provenance": "operator_supplied",
            }
        if profile is None:
            raise ApiError(404, "SPACECRAFT_NOT_FOUND", f"Spacecraft '{spacecraft_id}' was not found.")
        return to_json_compatible(profile)

    def get_fleet_summary(self) -> dict[str, Any]:
        """Compute fleet readouts from each spacecraft's current synthetic analysis."""
        members: list[dict[str, Any]] = []
        for entry in self._fleet:
            result = self.get_workspace_analysis(entry.spacecraft_id)
            health = result["subsystem_health"]
            detections = result["detection_summary"]["detections"]
            incidents = result["incidents"]
            members.append(
                {
                    "spacecraft_id": entry.spacecraft_id,
                    "name": entry.display_name,
                    "profile_label": entry.profile_label,
                    "overall_health": health["overall_status"],
                    "subsystem_health": {
                        name: subsystem["status"]
                        for name, subsystem in health["subsystems"].items()
                    },
                    "detection_count": len(detections),
                    "incident_count": len(incidents),
                    "run_id": result["run_id"],
                    "provenance": "SYNTHETIC_MVP",
                }
            )
        for profile in self._satellites.list():
            subsystem_health = {
                subsystem: "UNKNOWN"
                for subsystem in sorted({channel.subsystem for channel in profile.channels if channel.subsystem})
            }
            members.append(
                {
                    "spacecraft_id": profile.spacecraft_id,
                    "name": profile.name,
                    "profile_label": "operator-supplied metadata; telemetry not connected",
                    "overall_health": "UNKNOWN",
                    "subsystem_health": subsystem_health,
                    "detection_count": 0,
                    "incident_count": 0,
                    # Preserve the fleet-summary string contract while making
                    # the absence of telemetry analysis explicit.
                    "run_id": "NOT_ANALYZED",
                    "provenance": "OPERATOR_SUPPLIED",
                }
            )

        severity_order = {"CRITICAL": 0, "DEGRADED": 1, "UNKNOWN": 2, "HEALTHY": 3}
        fleet_status = min(
            (member["overall_health"] for member in members),
            key=lambda status: severity_order.get(status, 2),
            default="UNKNOWN",
        )
        burden_ranked = sorted(
            members,
            key=lambda member: (-member["detection_count"], member["spacecraft_id"]),
        )
        subsystem_ids = sorted(
            {subsystem for member in members for subsystem in member["subsystem_health"]}
        )
        comparisons = {
            subsystem: {
                status: sum(
                    member["subsystem_health"].get(subsystem) == status
                    for member in members
                )
                for status in ("HEALTHY", "DEGRADED", "CRITICAL", "UNKNOWN")
            }
            for subsystem in subsystem_ids
        }
        return {
            "is_synthetic": True,
            "provenance": "SYNTHETIC_MVP",
            "spacecraft_count": len(members),
            "fleet_health": fleet_status,
            "members": members,
            "subsystem_comparison_counts": comparisons,
            "highest_detection_burden_spacecraft": burden_ranked[0]["spacecraft_id"] if burden_ranked else None,
            "detection_burden_definition": "count of detector-produced intervals; not a physical risk score",
            "cross_spacecraft_causality": "not inferred; co-occurrence is descriptive only",
        }

    def answer_assistant(self, query: str, spacecraft_id: str | None = None) -> dict[str, Any]:
        """Retrieve internal evidence first, then return a deterministic assistant response."""
        try:
            response = self._assistant.ask(query, spacecraft_id)
        except ValueError as exc:
            raise ApiError(400, "INVALID_PARAMETER", str(exc)) from exc
        return to_json_compatible(response)

    def run_ml_experiment(self, req: MLExperimentRequest) -> dict[str, Any]:
        """Run or retrieve the full deterministic synthetic ML experiment."""
        report = run_full_synthetic_experiment(seed=req.seed)
        experiment_id = report["experiment_id"]
        with self._runs_lock:
            self._ml_experiments[experiment_id] = report
        return report

    def get_ml_experiment(self, experiment_id: str) -> dict[str, Any]:
        """Retrieve a previously executed ML experiment from in-memory storage."""
        with self._runs_lock:
            report = self._ml_experiments.get(experiment_id)
        if report is None:
            raise ApiError(404, "EXPERIMENT_NOT_FOUND", f"ML experiment '{experiment_id}' was not found.")
        return report

    def get_workspace_analysis(self, spacecraft_id: str) -> dict[str, Any]:
        """Return the deterministic default analysis used by workspace read models."""
        self.get_spacecraft(spacecraft_id)
        if self._satellites.get(spacecraft_id) is not None:
            raise ApiError(
                409,
                "TELEMETRY_NOT_CONNECTED",
                "This operator-supplied satellite has metadata only; telemetry ingestion is not connected.",
            )
        req = AnalysisRequest(spacecraft_id=spacecraft_id)
        run_id = self._deterministic_run_id(req)
        with self._runs_lock:
            existing = self._runs.get(run_id)
        return existing if existing is not None else self.run_analysis(req)

    def get_workspace_channels(self, spacecraft_id: str) -> dict[str, Any]:
        """Return channel metadata in the resource shape used by the dashboard."""
        operator_profile = self._satellites.get(spacecraft_id)
        if operator_profile is not None:
            return {
                "spacecraft_id": spacecraft_id,
                "is_synthetic": False,
                "provenance": "operator_supplied",
                "telemetry_connected": False,
                "channels": [
                    {
                        "id": channel.channel_id,
                        "name": channel.name,
                        "subsystem": channel.subsystem,
                        "unit": channel.unit,
                        "description": channel.description,
                        "sampling_interval_s": channel.sampling_interval_s,
                        "sample_count": None,
                    }
                    for channel in operator_profile.channels
                ],
                "note": "Channel metadata is registered, but telemetry data is not connected.",
            }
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
        if self._satellites.get(spacecraft_id) is not None:
            raise ApiError(
                409,
                "TELEMETRY_NOT_CONNECTED",
                "This operator-supplied satellite has metadata only; telemetry ingestion is not connected.",
            )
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
        if self._satellites.get(spacecraft_id) is not None:
            return {
                "spacecraft_id": spacecraft_id,
                "is_synthetic": False,
                "incidents": [],
                "note": "No incidents are evaluated until telemetry is connected.",
            }
        result = self.get_workspace_analysis(spacecraft_id)
        return {
            "spacecraft_id": spacecraft_id,
            "is_synthetic": True,
            "incidents": result["incidents"],
        }

    def get_workspace_health(self, spacecraft_id: str) -> dict[str, Any]:
        """Return health statuses and explicit reasons for a spacecraft workspace."""
        operator_profile = self._satellites.get(spacecraft_id)
        if operator_profile is not None:
            subsystems = {
                subsystem: {"status": "UNKNOWN", "reasons": ["Telemetry is not connected."], "explanation": "Telemetry is not connected."}
                for subsystem in ("EPS", "TCS", "ADCS", "COMMS")
            }
            return {
                "health": {
                    "overall": {"status": "UNKNOWN", "reasons": ["Operator-supplied metadata is registered, but telemetry is not connected."]},
                    "subsystems": subsystems,
                    "evaluated_at": None,
                },
                "spacecraft_id": spacecraft_id,
                "is_synthetic": False,
                "provenance": "operator_supplied",
            }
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
        if self._satellites.get(spacecraft_id) is not None:
            return {
                "reasoning": {
                    "engine": {"name": "ORBIT Evidence-Grounded Incident Reasoning", "type": "not_run", "version": "synthetic-mvp"},
                    "patterns": [],
                    "channel_patterns": [],
                    "supporting_detections": [],
                    "evidence_strength": "INSUFFICIENT",
                    "limitations": ["Telemetry is not connected for this operator-supplied satellite."],
                    "suggested_investigations": ["Connect an approved telemetry ingestion adapter and register channel schemas."],
                },
                "spacecraft_id": spacecraft_id,
                "is_synthetic": False,
                "disclaimer": "No telemetry analysis was run.",
            }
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
        operator_profile = self._satellites.get(spacecraft_id)
        if operator_profile is not None:
            return {
                "spacecraft_id": spacecraft_id,
                "is_synthetic": False,
                "reports": [{
                    "id": f"{spacecraft_id}-PROFILE",
                    "title": f"Operator-Supplied Satellite Profile — {operator_profile.name}",
                    "created_at": None,
                    "summary": "Metadata registration record. Telemetry analysis has not started.",
                    "format": "text/markdown",
                    "url": None,
                    "content": (
                        f"# Operator-Supplied Satellite Profile — {operator_profile.name}\n\n"
                        f"- ID: `{operator_profile.spacecraft_id}`\n"
                        f"- Operator: `{operator_profile.operator}`\n"
                        f"- Mission: `{operator_profile.mission or 'not supplied'}`\n"
                        "- Telemetry status: `not connected`\n\n"
                        "This profile contains operator-supplied metadata only."
                    ),
                }],
            }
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
        detector = self._select_detector(req.detector_method, seed=req.seed)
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

    def _build_spacecraft_config(self, req: AnalysisRequest) -> SpacecraftConfig:
        entry = self._fleet_by_id.get(req.spacecraft_id)
        if entry is None:
            raise ApiError(
                404,
                "SPACECRAFT_NOT_FOUND",
                f"Spacecraft '{req.spacecraft_id}' was not found.",
            )
        base = entry.config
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
            seed=req.seed + entry.seed_offset,
            channels=channels,
            anomalies=anomalies,
        )

    @staticmethod
    def _select_detector(method: str, seed: int = 42) -> BaseDetector:
        if method == "robust_mad":
            return RobustMadDetector()
        if method == "statistical_threshold":
            return StatisticalThresholdDetector()
        if method == "causal_change":
            return CausalChangeDetector()
        if method == "neural_classifier":
            return NeuralClassifierDetector(seed=seed)
        raise ApiError(400, "INVALID_PARAMETER", f"Unsupported detector_method: {method}")

    @staticmethod
    def _deterministic_run_id(req: AnalysisRequest) -> str:
        payload = json.dumps(dataclasses.asdict(req), sort_keys=True)
        digest = hashlib.sha256(payload.encode("utf-8")).hexdigest()[:12]
        return f"RUN-{digest}"
