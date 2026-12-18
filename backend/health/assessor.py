"""Deterministic subsystem health assessor for ORBIT Synthetic-Data MVP."""

from __future__ import annotations

from backend.health.models import (
    ChannelHealth,
    HealthReport,
    HealthStatus,
    SubsystemHealth,
)
from backend.incidents.models import Incident, IncidentReport
from backend.preprocessing.models import PreprocessedDataset
from backend.synthetic.models import Subsystem


class SubsystemHealthAssessor:
    """Assesses channel and subsystem health from validated telemetry and incidents."""

    def assess(
        self,
        dataset: PreprocessedDataset,
        incident_report: IncidentReport,
    ) -> HealthReport:
        """Produce a deterministic HealthReport across all four subsystems."""
        if dataset.provenance != incident_report.provenance:
            raise ValueError(
                f"Provenance mismatch between dataset ({dataset.provenance}) "
                f"and incident_report ({incident_report.provenance})."
            )

        # Index incidents and detections by channel and subsystem
        incidents_by_channel: dict[str, list[Incident]] = {}
        detections_by_channel: dict[str, int] = {}
        incidents_by_subsystem: dict[Subsystem, list[Incident]] = {}

        for inc in incident_report.incidents:
            for sub in inc.subsystems:
                incidents_by_subsystem.setdefault(sub, []).append(inc)
            for ch_id in inc.channel_ids:
                incidents_by_channel.setdefault(ch_id, []).append(inc)
            for det in inc.contributing_detections:
                detections_by_channel[det.channel_id] = (
                    detections_by_channel.get(det.channel_id, 0) + 1
                )

        channel_health: dict[str, ChannelHealth] = {}
        channels_by_subsystem: dict[Subsystem, list[str]] = {}
        usable_by_subsystem: dict[Subsystem, bool] = {}

        for ch_id in sorted(dataset.channels.keys()):
            ch = dataset.channels[ch_id]
            val_res = dataset.validation_report.channel_results.get(ch_id)
            usable = bool(val_res is not None and val_res.usable)
            ch_incidents = incidents_by_channel.get(ch_id, [])
            ch_det_count = detections_by_channel.get(ch_id, 0)

            ch_status = self._status_from_incidents(usable, ch_incidents)
            channel_health[ch_id] = ChannelHealth(
                channel_id=ch_id,
                subsystem=ch.subsystem,
                status=ch_status,
                usable=usable,
                detection_count=ch_det_count,
                incident_ids=tuple(inc.incident_id for inc in ch_incidents),
            )
            channels_by_subsystem.setdefault(ch.subsystem, []).append(ch_id)
            if usable:
                usable_by_subsystem[ch.subsystem] = True

        subsystem_health: dict[Subsystem, SubsystemHealth] = {}
        for sub in Subsystem:
            sub_channels = tuple(channels_by_subsystem.get(sub, []))
            has_usable = usable_by_subsystem.get(sub, False)
            sub_incidents = incidents_by_subsystem.get(sub, [])
            sub_det_count = sum(
                1
                for inc in sub_incidents
                for det in inc.contributing_detections
                if det.subsystem == sub
            )
            status = self._status_from_incidents(has_usable, sub_incidents)
            explanation = self._build_explanation(sub, status, sub_channels, sub_incidents)

            subsystem_health[sub] = SubsystemHealth(
                subsystem=sub,
                status=status,
                contributing_channels=sub_channels,
                incident_ids=tuple(inc.incident_id for inc in sub_incidents),
                detection_count=sub_det_count,
                explanation=explanation,
                provenance=dataset.provenance,
            )

        overall_status = self._aggregate_overall_status(subsystem_health)
        return HealthReport(
            spacecraft_id=dataset.provenance.spacecraft_id,
            overall_status=overall_status,
            subsystems=subsystem_health,
            channels=channel_health,
            provenance=dataset.provenance,
        )

    @staticmethod
    def _status_from_incidents(usable: bool, incidents: list[Incident]) -> HealthStatus:
        if not usable:
            return HealthStatus.UNKNOWN
        if not incidents:
            return HealthStatus.HEALTHY
        if any(inc.severity == "critical" for inc in incidents):
            return HealthStatus.CRITICAL
        return HealthStatus.DEGRADED

    @staticmethod
    def _aggregate_overall_status(
        subsystems: dict[Subsystem, SubsystemHealth],
    ) -> HealthStatus:
        statuses = {sh.status for sh in subsystems.values()}
        if HealthStatus.CRITICAL in statuses:
            return HealthStatus.CRITICAL
        if HealthStatus.DEGRADED in statuses:
            return HealthStatus.DEGRADED
        if HealthStatus.UNKNOWN in statuses:
            return HealthStatus.UNKNOWN
        return HealthStatus.HEALTHY

    @staticmethod
    def _build_explanation(
        subsystem: Subsystem,
        status: HealthStatus,
        channels: tuple[str, ...],
        incidents: list[Incident],
    ) -> str:
        if status == HealthStatus.UNKNOWN:
            return (
                f"{subsystem.value} status is UNKNOWN due to missing or invalid telemetry coverage."
            )
        if status == HealthStatus.HEALTHY:
            return (
                f"{subsystem.value} is HEALTHY across {len(channels)} valid channel(s) "
                f"({', '.join(channels)}) with no active incidents."
            )
        inc_ids = ", ".join(inc.incident_id for inc in incidents)
        return (
            f"{subsystem.value} is {status.value} due to {len(incidents)} incident(s) "
            f"[{inc_ids}] across channel(s) ({', '.join(channels)})."
        )
