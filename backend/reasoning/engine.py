"""Evidence-grounded incident reasoning engine for ORBIT Synthetic-Data MVP."""

from __future__ import annotations

from backend.health.models import HealthReport, HealthStatus
from backend.incidents.models import Incident, IncidentReport
from backend.reasoning.models import (
    AnomalyPattern,
    EvidenceStrength,
    IncidentExplanation,
    ReasoningReport,
)
from backend.reasoning.patterns import infer_channel_patterns, infer_patterns
from backend.synthetic.models import Subsystem

_INVESTIGATION_BY_SUBSYSTEM: dict[Subsystem, str] = {
    Subsystem.EPS: "Inspect EPS bus voltage telemetry, load-current trends, and power-distribution switching logs.",
    Subsystem.TCS: "Examine thermal panel telemetry, heater-control states, and whether thermal shifts coincide with electrical loads.",
    Subsystem.ADCS: "Compare ADCS gyro measurements against redundant attitude sensors and reaction-wheel telemetry.",
    Subsystem.COMMS: "Review RF power telemetry, transponder mode transitions, and command history around the incident interval.",
}


class IncidentReasoningEngine:
    """Converts IncidentReport and HealthReport into structured engineering explanations."""

    def reason(
        self,
        incident_report: IncidentReport,
        health_report: HealthReport,
    ) -> ReasoningReport:
        """Generate a deterministic ReasoningReport without accessing ground-truth labels."""
        if incident_report.provenance != health_report.provenance:
            raise ValueError(
                f"Provenance mismatch between incident_report ({incident_report.provenance}) "
                f"and health_report ({health_report.provenance})."
            )

        health_ctx = {sub: sh.status for sub, sh in health_report.subsystems.items()}
        explanations = tuple(
            self._explain_incident(inc, health_ctx)
            for inc in incident_report.incidents
        )

        overall_summary = self._build_overall_summary(
            spacecraft_id=incident_report.spacecraft_id,
            explanations=explanations,
            overall_health=health_report.overall_status,
        )

        return ReasoningReport(
            spacecraft_id=incident_report.spacecraft_id,
            incident_explanations=explanations,
            overall_summary=overall_summary,
            subsystem_health_context=health_ctx,
            provenance=incident_report.provenance,
            is_synthetic=True,
        )

    def _explain_incident(
        self,
        incident: Incident,
        health_ctx: dict[Subsystem, HealthStatus],
    ) -> IncidentExplanation:
        patterns = infer_patterns(incident)
        ch_patterns = infer_channel_patterns(incident)
        strength = self._assess_evidence_strength(incident, patterns, health_ctx)

        sub_names = ", ".join(s.value for s in incident.subsystems) or "NONE"
        ch_names = ", ".join(incident.channel_ids) or "NONE"
        summary = (
            f"[SYNTHETIC] Incident {incident.incident_id} on {incident.spacecraft_id} "
            f"({sub_names}; channels: {ch_names}) over [{incident.start}, {incident.end}] "
            f"with severity={incident.severity} and {incident.detection_count} supporting detection(s)."
        )

        interpretations = self._build_interpretations(incident, patterns)
        investigations = self._build_investigations(incident)
        uncertainties = self._build_uncertainty_notes(incident, patterns, health_ctx)

        return IncidentExplanation(
            incident_id=incident.incident_id,
            spacecraft_id=incident.spacecraft_id,
            affected_subsystems=incident.subsystems,
            affected_channels=incident.channel_ids,
            summary=summary,
            observed_patterns=patterns,
            channel_patterns=ch_patterns,
            supporting_evidence=incident.contributing_detections,
            possible_interpretations=interpretations,
            recommended_investigations=investigations,
            uncertainty_notes=uncertainties,
            evidence_strength=strength,
            provenance=incident.provenance,
            is_synthetic=True,
        )

    @staticmethod
    def _assess_evidence_strength(
        incident: Incident,
        patterns: tuple[AnomalyPattern, ...],
        health_ctx: dict[Subsystem, HealthStatus],
    ) -> EvidenceStrength:
        if not incident.contributing_detections or patterns == (AnomalyPattern.INSUFFICIENT_EVIDENCE,):
            return EvidenceStrength.INSUFFICIENT

        has_unknown = any(health_ctx.get(s) == HealthStatus.UNKNOWN for s in incident.subsystems)
        if has_unknown:
            return EvidenceStrength.LOW

        peak_score = max(d.score for d in incident.contributing_detections)
        if len(incident.channel_ids) >= 2 and peak_score >= 5.0:
            return EvidenceStrength.STRONG
        if peak_score >= 3.5:
            return EvidenceStrength.MODERATE
        return EvidenceStrength.LOW

    @staticmethod
    def _build_interpretations(
        incident: Incident,
        patterns: tuple[AnomalyPattern, ...],
    ) -> tuple[str, ...]:
        notes: list[str] = []
        if AnomalyPattern.POINT_SPIKE in patterns:
            notes.append(
                "Observed transient high-amplitude excursion; may reflect a sensor glitch, "
                "transient load, or brief telemetry disturbance (not a confirmed component failure)."
            )
        if AnomalyPattern.SUSTAINED_STEP_SHIFT in patterns:
            notes.append(
                "Observed sustained baseline shift; may indicate a mode transition, "
                "offset change, or persistent abnormal operating state requiring verification."
            )
        if AnomalyPattern.GRADUAL_DRIFT in patterns:
            notes.append(
                "Observed gradual deviation over time; may reflect thermal/electrical drift "
                "or slow operational state evolution."
            )
        if AnomalyPattern.CROSS_CHANNEL_SIMULTANEOUS in patterns:
            notes.append(
                "Multiple channels exhibited overlapping anomalies; temporal co-occurrence "
                "is noted for investigation but does not establish physical causality."
            )
        if not notes:
            notes.append(
                "Available detection evidence is limited; abnormal telemetry is present "
                "without a specific confirmed failure mechanism."
            )
        return tuple(notes)

    @staticmethod
    def _build_investigations(incident: Incident) -> tuple[str, ...]:
        recs = [
            _INVESTIGATION_BY_SUBSYSTEM[sub]
            for sub in incident.subsystems
            if sub in _INVESTIGATION_BY_SUBSYSTEM
        ]
        recs.append(
            f"Review command history and operational mode logs around [{incident.start}, {incident.end}]."
        )
        return tuple(recs)

    @staticmethod
    def _build_uncertainty_notes(
        incident: Incident,
        patterns: tuple[AnomalyPattern, ...],
        health_ctx: dict[Subsystem, HealthStatus],
    ) -> tuple[str, ...]:
        notes: list[str] = [
            "Synthetic-MVP reasoning is based on univariate detector outputs and does not "
            "incorporate ground-truth labels or physical spacecraft models."
        ]
        unknown_subs = [s.value for s in incident.subsystems if health_ctx.get(s) == HealthStatus.UNKNOWN]
        if unknown_subs:
            notes.append(
                f"Subsystem(s) {', '.join(unknown_subs)} have UNKNOWN health status due to "
                "missing or unusable telemetry; conclusions are limited."
            )
        if AnomalyPattern.INSUFFICIENT_EVIDENCE in patterns:
            notes.append("Detection evidence is insufficient to classify a specific anomaly pattern.")
        return tuple(notes)

    @staticmethod
    def _build_overall_summary(
        spacecraft_id: str,
        explanations: tuple[IncidentExplanation, ...],
        overall_health: HealthStatus,
    ) -> str:
        if not explanations:
            return (
                f"[SYNTHETIC] No incidents reported for {spacecraft_id}; "
                f"overall subsystem health is {overall_health.value}."
            )
        return (
            f"[SYNTHETIC] Generated {len(explanations)} evidence-grounded incident explanation(s) "
            f"for {spacecraft_id}; overall subsystem health is {overall_health.value}."
        )
