"""Unit tests for ORBIT Evidence-Grounded Incident Reasoning Engine."""

from __future__ import annotations

import dataclasses
import unittest

from backend.detection import RobustMadDetector
from backend.detection.models import DetectedAnomaly, DetectionReport
from backend.health import HealthStatus, SubsystemHealthAssessor
from backend.incidents import IncidentEngine, IncidentReport
from backend.preprocessing import PreprocessingPipeline
from backend.reasoning import (
    AnomalyPattern,
    EvidenceStrength,
    IncidentReasoningEngine,
)
from backend.synthetic import Subsystem, SyntheticTelemetryEngine, default_spacecraft_config


class TestIncidentReasoningEngine(unittest.TestCase):
    """Tests for IncidentReasoningEngine and infer_patterns."""

    def setUp(self) -> None:
        self.engine = SyntheticTelemetryEngine()
        self.pipeline = PreprocessingPipeline()
        self.detector = RobustMadDetector()
        self.inc_engine = IncidentEngine()
        self.assessor = SubsystemHealthAssessor()
        self.reasoner = IncidentReasoningEngine()

        self.prep_ds = self.pipeline.fit_transform(
            self.engine.generate(default_spacecraft_config(seed=42)),
            method="robust_mad_z",
        )
        self.det_rep = self.detector.detect(self.prep_ds)
        self.inc_rep = self.inc_engine.group([self.det_rep])[0]
        self.health_rep = self.assessor.assess(self.prep_ds, self.inc_rep)

    def test_full_pipeline_cross_channel_and_cross_subsystem_explanations(self) -> None:
        report = self.reasoner.reason(self.inc_rep, self.health_rep)
        self.assertTrue(report.is_synthetic)
        self.assertTrue(report.provenance.is_synthetic)
        self.assertEqual(len(report.incident_explanations), 2)

        # First incident: EPS-BUS-V (step_shift) + ADCS-GYRO-X (point_spike)
        exp0 = report.incident_explanations[0]
        self.assertIn(AnomalyPattern.SUSTAINED_STEP_SHIFT, exp0.observed_patterns)
        self.assertIn(AnomalyPattern.POINT_SPIKE, exp0.observed_patterns)
        self.assertIn(AnomalyPattern.CROSS_CHANNEL_SIMULTANEOUS, exp0.observed_patterns)
        self.assertIn(AnomalyPattern.CROSS_SUBSYSTEM_ACTIVITY, exp0.observed_patterns)
        self.assertEqual(exp0.evidence_strength, EvidenceStrength.STRONG)
        self.assertEqual(exp0.supporting_evidence, self.inc_rep.incidents[0].contributing_detections)
        self.assertTrue(any("not a confirmed component failure" in p for p in exp0.possible_interpretations))
        self.assertTrue(any("EPS" in r for r in exp0.recommended_investigations))
        self.assertTrue(any("ADCS" in r for r in exp0.recommended_investigations))

        # Per-channel pattern attribution: no cross-channel leakage
        self.assertEqual(exp0.channel_patterns["ADCS-GYRO-X"], (AnomalyPattern.POINT_SPIKE,))
        self.assertEqual(exp0.channel_patterns["EPS-BUS-V"], (AnomalyPattern.SUSTAINED_STEP_SHIFT,))

    def test_single_channel_gradual_drift_and_repeated_channel_patterns(self) -> None:
        d1 = DetectedAnomaly("TCS-PANEL-T", Subsystem.TCS, 80, 90, 4.2, "medium", "causal_change", {})
        d2 = DetectedAnomaly("TCS-PANEL-T", Subsystem.TCS, 93, 100, 4.8, "medium", "causal_change", {})
        rep = DetectionReport("causal_change", self.prep_ds.provenance, (d1, d2))
        inc_rep = self.inc_engine.group([rep])[0]
        health_rep = self.assessor.assess(self.prep_ds, inc_rep)

        reasoning = self.reasoner.reason(inc_rep, health_rep)
        exp = reasoning.incident_explanations[0]
        self.assertIn(AnomalyPattern.GRADUAL_DRIFT, exp.observed_patterns)
        self.assertIn(AnomalyPattern.REPEATED_CHANNEL_ANOMALIES, exp.observed_patterns)
        self.assertEqual(exp.evidence_strength, EvidenceStrength.MODERATE)

    def test_unknown_subsystem_health_limits_evidence_and_adds_uncertainty(self) -> None:
        # Mark EPS health as UNKNOWN
        eps_unknown = dataclasses.replace(
            self.health_rep.subsystems[Subsystem.EPS],
            status=HealthStatus.UNKNOWN,
        )
        modified_health = dataclasses.replace(
            self.health_rep,
            subsystems={**self.health_rep.subsystems, Subsystem.EPS: eps_unknown},
        )
        reasoning = self.reasoner.reason(self.inc_rep, modified_health)
        exp0 = reasoning.incident_explanations[0]
        self.assertEqual(exp0.evidence_strength, EvidenceStrength.LOW)
        self.assertTrue(any("UNKNOWN health status" in u for u in exp0.uncertainty_notes))

    def test_empty_incident_report_and_insufficient_evidence(self) -> None:
        empty_inc = IncidentReport(
            spacecraft_id=self.prep_ds.provenance.spacecraft_id,
            temporal_gap=5,
            provenance=self.prep_ds.provenance,
            incidents=(),
        )
        empty_health = self.assessor.assess(self.prep_ds, empty_inc)
        reasoning = self.reasoner.reason(empty_inc, empty_health)
        self.assertEqual(len(reasoning.incident_explanations), 0)
        self.assertIn("No incidents reported", reasoning.overall_summary)

        # Incident with no contributing detections -> INSUFFICIENT_EVIDENCE
        blank_inc = dataclasses.replace(
            self.inc_rep.incidents[0],
            contributing_detections=(),
            detection_count=0,
        )
        insuff_rep = dataclasses.replace(self.inc_rep, incidents=(blank_inc,))
        insuff_reasoning = self.reasoner.reason(insuff_rep, self.health_rep)
        exp = insuff_reasoning.incident_explanations[0]
        self.assertEqual(exp.observed_patterns, (AnomalyPattern.INSUFFICIENT_EVIDENCE,))
        self.assertEqual(exp.evidence_strength, EvidenceStrength.INSUFFICIENT)

    def test_provenance_mismatch_rejected_and_determinism_preserved(self) -> None:
        bad_prov = dataclasses.replace(self.health_rep.provenance, seed=999)
        bad_health = dataclasses.replace(self.health_rep, provenance=bad_prov)
        with self.assertRaises(ValueError):
            self.reasoner.reason(self.inc_rep, bad_health)

        r1 = self.reasoner.reason(self.inc_rep, self.health_rep)
        r2 = self.reasoner.reason(self.inc_rep, self.health_rep)
        self.assertEqual(r1, r2)

    def test_single_channel_repeated_detections_not_strong(self) -> None:
        d1 = DetectedAnomaly("EPS-BUS-V", Subsystem.EPS, 10, 25, 6.5, "high", "robust_mad", {})
        d2 = DetectedAnomaly("EPS-BUS-V", Subsystem.EPS, 28, 40, 7.0, "high", "robust_mad", {})
        rep = DetectionReport("robust_mad", self.prep_ds.provenance, (d1, d2))
        inc_rep = self.inc_engine.group([rep])[0]
        health_rep = self.assessor.assess(self.prep_ds, inc_rep)

        reasoning = self.reasoner.reason(inc_rep, health_rep)
        exp = reasoning.incident_explanations[0]
        self.assertEqual(exp.evidence_strength, EvidenceStrength.MODERATE)
        self.assertNotEqual(exp.evidence_strength, EvidenceStrength.STRONG)

    def test_ground_truth_isolation_in_reasoning_pipeline(self) -> None:
        stripped_channels = {
            k: dataclasses.replace(v, ground_truth_intervals=())
            for k, v in self.prep_ds.channels.items()
        }
        stripped_ds = dataclasses.replace(self.prep_ds, channels=stripped_channels)
        det_stripped = self.detector.detect(stripped_ds)
        inc_stripped = self.inc_engine.group([det_stripped])[0]
        health_stripped = self.assessor.assess(stripped_ds, inc_stripped)

        r_orig = self.reasoner.reason(self.inc_rep, self.health_rep)
        r_stripped = self.reasoner.reason(inc_stripped, health_stripped)
        self.assertEqual(r_orig, r_stripped)


if __name__ == "__main__":
    unittest.main()
