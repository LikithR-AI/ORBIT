"""Unit tests for ORBIT Spacecraft Subsystem Health Assessment."""

from __future__ import annotations

import dataclasses
import unittest

from backend.detection import RobustMadDetector
from backend.health import HealthStatus, SubsystemHealthAssessor
from backend.incidents import IncidentEngine, IncidentReport
from backend.preprocessing import PreprocessingPipeline
from backend.synthetic import Subsystem, SyntheticTelemetryEngine, default_spacecraft_config


class TestSubsystemHealthAssessor(unittest.TestCase):
    """Tests for SubsystemHealthAssessor covering all four subsystems and edge cases."""

    def setUp(self) -> None:
        self.engine = SyntheticTelemetryEngine()
        self.pipeline = PreprocessingPipeline()
        self.detector = RobustMadDetector()
        self.inc_engine = IncidentEngine()
        self.assessor = SubsystemHealthAssessor()

        self.prep_ds = self.pipeline.fit_transform(
            self.engine.generate(default_spacecraft_config(seed=42)),
            method="robust_mad_z",
        )
        self.det_rep = self.detector.detect(self.prep_ds)
        self.inc_rep = self.inc_engine.group([self.det_rep])[0]

    def test_all_four_subsystems_assessed_with_critical_and_degraded(self) -> None:
        report = self.assessor.assess(self.prep_ds, self.inc_rep)
        self.assertEqual(set(report.subsystems.keys()), set(Subsystem))
        self.assertTrue(report.provenance.is_synthetic)
        self.assertFalse(report.provenance.nasa_smap_msl_compatible)

        # EPS + ADCS share a critical incident; COMMS + TCS share a medium incident
        self.assertEqual(report.subsystems[Subsystem.EPS].status, HealthStatus.CRITICAL)
        self.assertEqual(report.subsystems[Subsystem.ADCS].status, HealthStatus.CRITICAL)
        self.assertEqual(report.subsystems[Subsystem.COMMS].status, HealthStatus.DEGRADED)
        self.assertEqual(report.subsystems[Subsystem.TCS].status, HealthStatus.DEGRADED)
        self.assertEqual(report.overall_status, HealthStatus.CRITICAL)

    def test_healthy_subsystems_with_empty_incident_report(self) -> None:
        empty_inc = IncidentReport(
            spacecraft_id=self.prep_ds.provenance.spacecraft_id,
            temporal_gap=5,
            provenance=self.prep_ds.provenance,
            incidents=(),
        )
        report = self.assessor.assess(self.prep_ds, empty_inc)
        self.assertEqual(report.overall_status, HealthStatus.HEALTHY)
        for sub in Subsystem:
            self.assertEqual(report.subsystems[sub].status, HealthStatus.HEALTHY)

    def test_missing_or_unusable_telemetry_is_unknown_never_healthy(self) -> None:
        # Remove COMMS channel from dataset and mark EPS unusable in validation_report
        reduced_channels = {
            k: v for k, v in self.prep_ds.channels.items() if k != "COMMS-RF-PWR"
        }
        eps_val = dataclasses.replace(
            self.prep_ds.validation_report.channel_results["EPS-BUS-V"],
            usable=False,
        )
        updated_val = dataclasses.replace(
            self.prep_ds.validation_report,
            channel_results={
                **self.prep_ds.validation_report.channel_results,
                "EPS-BUS-V": eps_val,
            },
        )
        modified_ds = dataclasses.replace(
            self.prep_ds,
            channels=reduced_channels,
            validation_report=updated_val,
        )
        empty_inc = IncidentReport(
            spacecraft_id=modified_ds.provenance.spacecraft_id,
            temporal_gap=5,
            provenance=modified_ds.provenance,
            incidents=(),
        )
        report = self.assessor.assess(modified_ds, empty_inc)
        self.assertEqual(report.subsystems[Subsystem.COMMS].status, HealthStatus.UNKNOWN)
        self.assertEqual(report.subsystems[Subsystem.EPS].status, HealthStatus.UNKNOWN)
        self.assertEqual(report.subsystems[Subsystem.TCS].status, HealthStatus.HEALTHY)
        self.assertEqual(report.subsystems[Subsystem.ADCS].status, HealthStatus.HEALTHY)
        self.assertEqual(report.overall_status, HealthStatus.UNKNOWN)

    def test_critical_and_degraded_take_precedence_over_unknown(self) -> None:
        reduced_channels = {
            k: v for k, v in self.prep_ds.channels.items() if k != "TCS-PANEL-T"
        }
        modified_ds = dataclasses.replace(self.prep_ds, channels=reduced_channels)
        # Keep only the critical EPS+ADCS incident
        crit_only_inc = dataclasses.replace(
            self.inc_rep,
            incidents=tuple(i for i in self.inc_rep.incidents if i.severity == "critical"),
        )
        crit_report = self.assessor.assess(modified_ds, crit_only_inc)
        self.assertEqual(crit_report.subsystems[Subsystem.TCS].status, HealthStatus.UNKNOWN)
        self.assertEqual(crit_report.overall_status, HealthStatus.CRITICAL)

        # Keep only the non-critical COMMS+TCS incident
        deg_only_inc = dataclasses.replace(
            self.inc_rep,
            incidents=tuple(i for i in self.inc_rep.incidents if i.severity != "critical"),
        )
        deg_report = self.assessor.assess(modified_ds, deg_only_inc)
        self.assertEqual(deg_report.subsystems[Subsystem.TCS].status, HealthStatus.UNKNOWN)
        self.assertEqual(deg_report.overall_status, HealthStatus.DEGRADED)

    def test_provenance_mismatch_with_same_spacecraft_id_rejected(self) -> None:
        mismatched_prov = dataclasses.replace(self.inc_rep.provenance, seed=999)
        mismatched_inc = dataclasses.replace(self.inc_rep, provenance=mismatched_prov)
        with self.assertRaises(ValueError):
            self.assessor.assess(self.prep_ds, mismatched_inc)

    def test_determinism_and_incident_reference_preservation(self) -> None:
        r1 = self.assessor.assess(self.prep_ds, self.inc_rep)
        r2 = self.assessor.assess(self.prep_ds, self.inc_rep)
        self.assertEqual(r1, r2)
        self.assertGreater(len(r1.subsystems[Subsystem.EPS].incident_ids), 0)
        self.assertGreater(len(r1.channels["EPS-BUS-V"].incident_ids), 0)


if __name__ == "__main__":
    unittest.main()
