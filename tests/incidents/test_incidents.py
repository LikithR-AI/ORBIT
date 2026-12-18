"""Unit tests for ORBIT Incident Grouping & Correlation."""

from __future__ import annotations

import unittest

from backend.detection.models import DetectedAnomaly, DetectionReport
from backend.incidents import IncidentEngine, IncidentGroupingConfig
from backend.synthetic.models import Subsystem, SyntheticProvenance


def _prov(spacecraft_id: str = "ORBIT-SYNTH-01") -> SyntheticProvenance:
    return SyntheticProvenance(
        generator_version="0.1.0-mvp",
        seed=42,
        spacecraft_id=spacecraft_id,
        is_synthetic=True,
        data_source_label="SYNTHETIC_MVP",
        nasa_smap_msl_compatible=False,
    )


def _det(
    channel_id: str,
    subsystem: Subsystem,
    start: int,
    end: int,
    severity: str = "medium",
    score: float = 4.0,
    method: str = "robust_mad",
) -> DetectedAnomaly:
    return DetectedAnomaly(
        channel_id=channel_id,
        subsystem=subsystem,
        start=start,
        end=end,
        score=score,
        severity=severity,  # type: ignore[arg-type]
        method=method,
        evidence={"threshold": 3.5, "peak_index": start, "causal": True},
    )


class TestIncidentGroupingAndCorrelation(unittest.TestCase):
    """Tests for IncidentEngine and explain_correlation."""

    def test_two_detections_same_channel_within_gap_grouped(self) -> None:
        d1 = _det("EPS-BUS-V", Subsystem.EPS, 10, 15, severity="low")
        d2 = _det("EPS-BUS-V", Subsystem.EPS, 18, 22, severity="high")
        rep = DetectionReport(method="robust_mad", provenance=_prov(), detections=(d1, d2))

        inc_reps = IncidentEngine(IncidentGroupingConfig(temporal_gap=5)).group([rep])
        self.assertEqual(len(inc_reps), 1)
        incidents = inc_reps[0].incidents
        self.assertEqual(len(incidents), 1)
        inc = incidents[0]
        self.assertEqual(inc.start, 10)
        self.assertEqual(inc.end, 22)
        self.assertEqual(inc.detection_count, 2)
        self.assertEqual(inc.channel_ids, ("EPS-BUS-V",))
        self.assertIn("repeated_channel_activity:EPS-BUS-V", inc.correlation_reasons)
        self.assertEqual(inc.contributing_detections, (d1, d2))

    def test_simultaneous_detections_across_channels_and_subsystems(self) -> None:
        d1 = _det("EPS-BUS-V", Subsystem.EPS, 40, 65, severity="high")
        d2 = _det("ADCS-GYRO-X", Subsystem.ADCS, 50, 52, severity="critical")
        rep = DetectionReport(method="robust_mad", provenance=_prov(), detections=(d1, d2))

        inc_reps = IncidentEngine(IncidentGroupingConfig(temporal_gap=5)).group([rep])
        inc = inc_reps[0].incidents[0]
        self.assertEqual(inc.start, 40)
        self.assertEqual(inc.end, 65)
        self.assertEqual(inc.subsystems, (Subsystem.ADCS, Subsystem.EPS))
        self.assertEqual(inc.severity, "critical")
        self.assertIn("temporal_overlap:intervals_intersect", inc.correlation_reasons)
        self.assertIn("cross_subsystem_activity:ADCS,EPS", inc.correlation_reasons)
        self.assertIn("does not establish physical causality", inc.correlation_summary)

    def test_separate_incidents_outside_temporal_gap(self) -> None:
        d1 = _det("EPS-BUS-V", Subsystem.EPS, 10, 15)
        d2 = _det("TCS-PANEL-T", Subsystem.TCS, 30, 40)
        rep = DetectionReport(method="robust_mad", provenance=_prov(), detections=(d1, d2))

        inc_reps = IncidentEngine(IncidentGroupingConfig(temporal_gap=5)).group([rep])
        self.assertEqual(len(inc_reps[0].incidents), 2)
        self.assertEqual(inc_reps[0].incidents[0].start, 10)
        self.assertEqual(inc_reps[0].incidents[1].start, 30)

    def test_different_spacecraft_never_grouped(self) -> None:
        r1 = DetectionReport(
            method="robust_mad",
            provenance=_prov("SC-ALPHA"),
            detections=(_det("EPS-1", Subsystem.EPS, 10, 20),),
        )
        r2 = DetectionReport(
            method="robust_mad",
            provenance=_prov("SC-BETA"),
            detections=(_det("EPS-1", Subsystem.EPS, 12, 22),),
        )

        inc_reps = IncidentEngine(IncidentGroupingConfig(temporal_gap=5)).group([r1, r2])
        self.assertEqual(len(inc_reps), 2)
        self.assertEqual(inc_reps[0].spacecraft_id, "SC-ALPHA")
        self.assertEqual(inc_reps[1].spacecraft_id, "SC-BETA")
        self.assertEqual(len(inc_reps[0].incidents), 1)
        self.assertEqual(len(inc_reps[1].incidents), 1)

    def test_empty_detection_reports_and_determinism(self) -> None:
        empty_rep = DetectionReport(method="robust_mad", provenance=_prov(), detections=())
        engine = IncidentEngine()
        res = engine.group([empty_rep])
        self.assertEqual(len(res), 1)
        self.assertEqual(len(res[0].incidents), 0)
        self.assertEqual(engine.group([]), [])

        d1 = _det("EPS-BUS-V", Subsystem.EPS, 40, 65, severity="high")
        d2 = _det("TCS-PANEL-T", Subsystem.TCS, 68, 75, severity="low")
        rep = DetectionReport(method="robust_mad", provenance=_prov(), detections=(d2, d1))
        out1 = engine.group([rep])
        out2 = engine.group([rep])
        self.assertEqual(out1, out2)
        self.assertTrue(out1[0].incidents[0].incident_id.startswith("INC-"))


if __name__ == "__main__":
    unittest.main()
