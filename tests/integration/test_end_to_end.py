"""End-to-end integration and reliability tests for the ORBIT Synthetic-Data MVP."""

from __future__ import annotations

import concurrent.futures
import dataclasses
import json
import threading
import unittest
import urllib.error
import urllib.request
from typing import Any

from backend.api import AnalysisRequest, OrbitApiService, create_server
from backend.detection import (
    CausalChangeDetector,
    RobustMadDetector,
    StatisticalThresholdDetector,
)
from backend.health import HealthStatus, SubsystemHealthAssessor
from backend.incidents import IncidentEngine
from backend.preprocessing import PreprocessingPipeline
from backend.reasoning import AnomalyPattern, EvidenceStrength, IncidentReasoningEngine
from backend.synthetic import (
    Subsystem,
    SyntheticTelemetryEngine,
    default_spacecraft_config,
)


class TestEndToEndIntegration(unittest.TestCase):
    """Validates the full 6-stage synthetic pipeline and HTTP API integration."""

    @classmethod
    def setUpClass(cls) -> None:
        cls.service = OrbitApiService()
        cls.token = cls.service.register_user("integration.test", "SecurePass123")["token"]
        cls.server = create_server(host="127.0.0.1", port=0, service=cls.service)
        cls.port = cls.server.server_address[1]
        cls.base_url = f"http://127.0.0.1:{cls.port}"
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls) -> None:
        cls.server.shutdown()
        cls.server.server_close()
        cls.thread.join(timeout=2)

    def _http_request(
        self, method: str, path: str, body: dict[str, Any] | str | None = None
    ) -> tuple[int, dict[str, Any]]:
        data: bytes | None = None
        headers: dict[str, str] = {}
        headers["Authorization"] = f"Bearer {self.token}"
        if body is not None:
            raw = body if isinstance(body, str) else json.dumps(body)
            data = raw.encode("utf-8")
            headers["Content-Type"] = "application/json"
        req = urllib.request.Request(
            f"{self.base_url}{path}", data=data, headers=headers, method=method
        )
        try:
            with urllib.request.urlopen(req, timeout=5) as resp:
                return resp.status, json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as err:
            with err:
                return err.code, json.loads(err.read().decode("utf-8"))

    def test_scenario_a_nominal_spacecraft_end_to_end(self) -> None:
        status, res = self._http_request(
            "POST",
            "/api/v1/analysis/run",
            {"spacecraft_id": "ORBIT-SYNTH-01", "seed": 42, "enable_anomalies": False},
        )
        self.assertEqual(status, 200)
        self.assertTrue(res["is_synthetic"])
        self.assertFalse(res["provenance"]["nasa_smap_msl_compatible"])
        self.assertEqual(res["detection_summary"]["detection_count"], 0)
        self.assertEqual(res["incidents"], [])
        self.assertEqual(res["subsystem_health"]["overall_status"], "HEALTHY")
        self.assertEqual(res["reasoning"]["incident_explanations"], [])

    def test_scenario_b_and_c_multi_anomaly_cross_subsystem_and_attribution(self) -> None:
        status, res = self._http_request(
            "POST",
            "/api/v1/analysis/run",
            {"spacecraft_id": "ORBIT-SYNTH-01", "seed": 42, "detector_method": "robust_mad"},
        )
        self.assertEqual(status, 200)
        self.assertEqual(res["subsystem_health"]["overall_status"], "CRITICAL")
        self.assertEqual(len(res["incidents"]), 2)

        exp0 = res["reasoning"]["incident_explanations"][0]
        self.assertEqual(exp0["channel_patterns"]["ADCS-GYRO-X"], ["point_spike"])
        self.assertEqual(exp0["channel_patterns"]["EPS-BUS-V"], ["sustained_step_shift"])
        self.assertIn("cross_channel_simultaneous", exp0["observed_patterns"])
        self.assertIn("cross_subsystem_activity", exp0["observed_patterns"])
        self.assertEqual(exp0["evidence_strength"], "STRONG")
        self.assertNotIn("ground_truth_intervals", json.dumps(res))

    def test_scenario_d_uncertain_unknown_health_and_insufficient_evidence(self) -> None:
        engine = SyntheticTelemetryEngine()
        pipeline = PreprocessingPipeline()
        detector = RobustMadDetector()
        inc_engine = IncidentEngine()
        assessor = SubsystemHealthAssessor()
        reasoner = IncidentReasoningEngine()

        prep_ds = pipeline.fit_transform(
            engine.generate(default_spacecraft_config(seed=42)), method="robust_mad_z"
        )
        # Drop TCS-PANEL-T to simulate missing telemetry coverage -> UNKNOWN
        reduced = {k: v for k, v in prep_ds.channels.items() if k != "TCS-PANEL-T"}
        partial_ds = dataclasses.replace(prep_ds, channels=reduced)
        det_rep = detector.detect(partial_ds)
        inc_rep = inc_engine.group([det_rep])[0]
        health_rep = assessor.assess(partial_ds, inc_rep)
        reasoning_rep = reasoner.reason(inc_rep, health_rep)

        self.assertEqual(health_rep.subsystems[Subsystem.TCS].status, HealthStatus.UNKNOWN)
        self.assertTrue(reasoning_rep.is_synthetic)

    def test_determinism_and_ground_truth_isolation_across_all_stages(self) -> None:
        svc = OrbitApiService()
        req = AnalysisRequest(spacecraft_id="ORBIT-SYNTH-01", seed=99, detector_method="statistical_threshold")
        r1 = svc.run_analysis(req)
        r2 = svc.run_analysis(req)
        self.assertEqual(r1, r2)
        self.assertTrue(r1["run_id"].startswith("RUN-"))

        # Verify ground-truth isolation directly on pipeline
        raw = SyntheticTelemetryEngine().generate(default_spacecraft_config(seed=99))
        prep = PreprocessingPipeline().fit_transform(raw, method="robust_mad_z")
        stripped = dataclasses.replace(
            prep,
            channels={
                k: dataclasses.replace(v, ground_truth_intervals=())
                for k, v in prep.channels.items()
            },
        )
        det1 = CausalChangeDetector().detect(prep)
        det2 = CausalChangeDetector().detect(stripped)
        self.assertEqual(det1, det2)

    def test_failure_handling_and_concurrent_api_requests(self) -> None:
        # Malformed JSON & invalid parameters never leak tracebacks
        for method, path, body, expected_status in (
            ("POST", "/api/v1/analysis/run", "{bad", 400),
            ("POST", "/api/v1/analysis/run", {"detector_method": "invalid"}, 400),
            ("GET", "/api/v1/analysis/RUN-missing", None, 404),
            ("GET", "/api/v1/unknown-route", None, 404),
        ):
            status, err = self._http_request(method, path, body)
            self.assertEqual(status, expected_status)
            self.assertNotIn("Traceback", json.dumps(err))

        # Concurrent requests do not corrupt in-memory storage
        def _call(seed: int) -> tuple[int, dict[str, Any]]:
            return self._http_request(
                "POST",
                "/api/v1/analysis/run",
                {"spacecraft_id": "ORBIT-SYNTH-01", "seed": seed},
            )

        with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
            results = list(pool.map(_call, [10, 20, 30, 40, 10, 20]))

        for status, res in results:
            self.assertEqual(status, 200)
            self.assertTrue(res["is_synthetic"])
            get_status, fetched = self._http_request("GET", f"/api/v1/analysis/{res['run_id']}")
            self.assertEqual(get_status, 200)
            self.assertEqual(fetched["run_id"], res["run_id"])


if __name__ == "__main__":
    unittest.main()
