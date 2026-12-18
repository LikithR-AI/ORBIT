"""Deterministic temporal grouping of anomaly detections into spacecraft incidents."""

from __future__ import annotations

import hashlib
from dataclasses import dataclass
from typing import Literal

from backend.detection.models import DetectedAnomaly, DetectionReport
from backend.incidents.correlation import explain_correlation
from backend.incidents.models import Incident, IncidentReport
from backend.synthetic.models import Subsystem, SyntheticProvenance

_SEVERITY_RANK: dict[str, int] = {
    "low": 1,
    "medium": 2,
    "high": 3,
    "critical": 4,
}


@dataclass(frozen=True)
class IncidentGroupingConfig:
    """Configuration for deterministic temporal incident grouping."""

    temporal_gap: int = 5

    def __post_init__(self) -> None:
        if self.temporal_gap < 0:
            raise ValueError("temporal_gap must be >= 0")


class IncidentEngine:
    """Groups DetectionReports into deterministic, explainable IncidentReports."""

    def __init__(self, config: IncidentGroupingConfig | None = None) -> None:
        self.config = config or IncidentGroupingConfig()

    def group(self, reports: tuple[DetectionReport, ...] | list[DetectionReport]) -> list[IncidentReport]:
        """Group detections per spacecraft without ever merging across spacecraft."""
        if not reports:
            return []

        by_spacecraft: dict[str, list[tuple[DetectedAnomaly, SyntheticProvenance]]] = {}
        provenance_by_sc: dict[str, SyntheticProvenance] = {}

        for rep in reports:
            sc_id = rep.provenance.spacecraft_id
            provenance_by_sc.setdefault(sc_id, rep.provenance)
            bucket = by_spacecraft.setdefault(sc_id, [])
            for det in rep.detections:
                bucket.append((det, rep.provenance))

        incident_reports: list[IncidentReport] = []
        for sc_id in sorted(by_spacecraft.keys()):
            prov = provenance_by_sc[sc_id]
            dets = [item[0] for item in by_spacecraft[sc_id]]
            incidents = self._group_spacecraft_detections(sc_id, prov, dets)
            incident_reports.append(
                IncidentReport(
                    spacecraft_id=sc_id,
                    temporal_gap=self.config.temporal_gap,
                    provenance=prov,
                    incidents=tuple(incidents),
                )
            )
        return incident_reports

    def _group_spacecraft_detections(
        self,
        spacecraft_id: str,
        provenance: SyntheticProvenance,
        detections: list[DetectedAnomaly],
    ) -> list[Incident]:
        if not detections:
            return []

        ordered = sorted(
            detections,
            key=lambda d: (d.start, d.end, d.channel_id, d.method),
        )

        clusters: list[list[DetectedAnomaly]] = []
        current_cluster: list[DetectedAnomaly] = [ordered[0]]
        current_end = ordered[0].end

        for det in ordered[1:]:
            if det.start <= current_end + self.config.temporal_gap + 1:
                current_cluster.append(det)
                if det.end > current_end:
                    current_end = det.end
            else:
                clusters.append(current_cluster)
                current_cluster = [det]
                current_end = det.end
        clusters.append(current_cluster)

        return [
            self._build_incident(spacecraft_id, provenance, tuple(cluster))
            for cluster in clusters
        ]

    def _build_incident(
        self,
        spacecraft_id: str,
        provenance: SyntheticProvenance,
        cluster: tuple[DetectedAnomaly, ...],
    ) -> Incident:
        start = min(d.start for d in cluster)
        end = max(d.end for d in cluster)
        subsystems = tuple(sorted({d.subsystem for d in cluster}, key=lambda s: s.value))
        channel_ids = tuple(sorted({d.channel_id for d in cluster}))
        severity = self._aggregate_severity(cluster)
        reasons, summary = explain_correlation(cluster, self.config.temporal_gap)
        inc_id = self._deterministic_id(spacecraft_id, start, end, channel_ids, cluster)

        return Incident(
            incident_id=inc_id,
            spacecraft_id=spacecraft_id,
            subsystems=subsystems,
            start=start,
            end=end,
            severity=severity,
            detection_count=len(cluster),
            channel_ids=channel_ids,
            contributing_detections=cluster,
            correlation_reasons=reasons,
            correlation_summary=summary,
            provenance=provenance,
        )

    @staticmethod
    def _aggregate_severity(
        cluster: tuple[DetectedAnomaly, ...],
    ) -> Literal["low", "medium", "high", "critical"]:
        best = max(cluster, key=lambda d: _SEVERITY_RANK[d.severity])
        return best.severity

    @staticmethod
    def _deterministic_id(
        spacecraft_id: str,
        start: int,
        end: int,
        channel_ids: tuple[str, ...],
        cluster: tuple[DetectedAnomaly, ...],
    ) -> str:
        payload = "|".join(
            [
                spacecraft_id,
                str(start),
                str(end),
                ",".join(channel_ids),
                ",".join(f"{d.channel_id}:{d.start}:{d.end}:{d.method}" for d in cluster),
            ]
        )
        digest = hashlib.sha256(payload.encode("utf-8")).hexdigest()[:12]
        return f"INC-{digest}"
