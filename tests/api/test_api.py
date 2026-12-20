"""Unit and integration tests for the ORBIT HTTP API."""

from __future__ import annotations

import json
import threading
import unittest
import urllib.error
import urllib.request
from typing import Any

from backend.api import OrbitApiService, create_server


class TestOrbitApi(unittest.TestCase):
    """Tests for ORBIT HTTP API endpoints, validation, determinism, and isolation."""

    @classmethod
    def setUpClass(cls) -> None:
        cls.service = OrbitApiService()
        cls.token = cls.service.register_user("api.test", "SecurePass123")["token"]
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

    def _request(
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
            f"{self.base_url}{path}",
            data=data,
            headers=headers,
            method=method,
        )
        try:
            with urllib.request.urlopen(req, timeout=5) as resp:
                return resp.status, json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as err:
            with err:
                return err.code, json.loads(err.read().decode("utf-8"))

    def test_health_and_api_info_and_spacecraft_endpoints(self) -> None:
        status, health = self._request("GET", "/health")
        self.assertEqual(status, 200)
        self.assertEqual(health["status"], "ok")
        self.assertTrue(health["is_synthetic"])

        status, info = self._request("GET", "/api/v1")
        self.assertEqual(status, 200)
        self.assertEqual(info["api_version"], "v1")
        self.assertIn("POST /api/v1/analysis/run", info["endpoints"])

        status, sc = self._request("GET", "/api/v1/spacecraft")
        self.assertEqual(status, 200)
        self.assertTrue(sc["is_synthetic"])
        self.assertFalse(sc["nasa_smap_msl_compatible"])
        self.assertEqual(sc["spacecraft"][0]["spacecraft_id"], "ORBIT-SYNTH-01")
        self.assertEqual(len(sc["spacecraft"]), 6)

    def test_run_analysis_and_retrieve_by_run_id_and_determinism(self) -> None:
        payload = {"spacecraft_id": "ORBIT-SYNTH-01", "seed": 42, "detector_method": "robust_mad"}
        status1, res1 = self._request("POST", "/api/v1/analysis/run", payload)
        status2, res2 = self._request("POST", "/api/v1/analysis/run", payload)
        self.assertEqual(status1, 200)
        self.assertEqual(status2, 200)
        self.assertEqual(res1, res2)
        self.assertTrue(res1["is_synthetic"])
        self.assertTrue(res1["provenance"]["is_synthetic"])
        self.assertFalse(res1["provenance"]["nasa_smap_msl_compatible"])
        self.assertNotIn("ground_truth_intervals", json.dumps(res1))

        run_id = res1["run_id"]
        status_get, fetched = self._request("GET", f"/api/v1/analysis/{run_id}")
        self.assertEqual(status_get, 200)
        self.assertEqual(fetched, res1)

    def test_invalid_requests_unknown_run_id_and_no_traceback_leakage(self) -> None:
        status, err = self._request("POST", "/api/v1/analysis/run", "{bad json")
        self.assertEqual(status, 400)
        self.assertEqual(err["error"]["code"], "INVALID_JSON")
        self.assertNotIn("Traceback", json.dumps(err))

        status, err = self._request("POST", "/api/v1/analysis/run", {"seed": "not-an-int"})
        self.assertEqual(status, 400)
        self.assertEqual(err["error"]["code"], "INVALID_PARAMETER")

        status, err = self._request("POST", "/api/v1/analysis/run", {"train_length": 2})
        self.assertEqual(status, 400)
        self.assertEqual(err["error"]["code"], "INVALID_PARAMETER")

        status, err = self._request("GET", "/api/v1/analysis/RUN-doesnotexist")
        self.assertEqual(status, 404)
        self.assertEqual(err["error"]["code"], "RUN_NOT_FOUND")

        status, err = self._request("GET", "/api/v1/nonexistent")
        self.assertEqual(status, 404)
        self.assertEqual(err["error"]["code"], "NOT_FOUND")

    def test_nominal_analysis_with_enable_anomalies_false(self) -> None:
        status, res = self._request(
            "POST",
            "/api/v1/analysis/run",
            {"spacecraft_id": "ORBIT-SYNTH-01", "seed": 42, "enable_anomalies": False},
        )
        self.assertEqual(status, 200)
        self.assertEqual(res["detection_summary"]["detection_count"], 0)
        self.assertEqual(res["incidents"], [])
        self.assertEqual(res["subsystem_health"]["overall_status"], "HEALTHY")

    def test_channel_telemetry_endpoint_and_cors_preflight(self) -> None:
        _, run = self._request(
            "POST",
            "/api/v1/analysis/run",
            {"spacecraft_id": "ORBIT-SYNTH-01", "seed": 42},
        )
        run_id = run["run_id"]
        status, tel = self._request("GET", f"/api/v1/analysis/{run_id}/telemetry/EPS-BUS-V")
        self.assertEqual(status, 200)
        self.assertEqual(tel["channel_id"], "EPS-BUS-V")
        self.assertEqual(tel["unit"], "V")
        self.assertTrue(tel["is_synthetic"])
        self.assertEqual(len(tel["original_telemetry"]), len(tel["normalized_telemetry"]))
        self.assertNotIn("ground_truth_intervals", json.dumps(tel))

        # Unknown channel -> 404
        st_404, err_404 = self._request("GET", f"/api/v1/analysis/{run_id}/telemetry/NO-SUCH-CH")
        self.assertEqual(st_404, 404)
        self.assertEqual(err_404["error"]["code"], "CHANNEL_NOT_FOUND")

        # CORS preflight from allowed origin
        req = urllib.request.Request(
            f"{self.base_url}/api/v1/analysis/run",
            headers={"Origin": "http://localhost:5500"},
            method="OPTIONS",
        )
        with urllib.request.urlopen(req, timeout=5) as resp:
            self.assertEqual(resp.status, 204)
            self.assertEqual(resp.headers.get("Access-Control-Allow-Origin"), "http://localhost:5500")

    def test_workspace_resource_endpoints(self) -> None:
        resource_paths = (
            "/api/v1/spacecraft/ORBIT-SYNTH-01/channels",
            "/api/v1/spacecraft/ORBIT-SYNTH-01/incidents",
            "/api/v1/spacecraft/ORBIT-SYNTH-01/health",
            "/api/v1/spacecraft/ORBIT-SYNTH-01/reasoning",
            "/api/v1/spacecraft/ORBIT-SYNTH-01/reports",
        )
        for path in resource_paths:
            status, payload = self._request("GET", path)
            self.assertEqual(status, 200, path)
            self.assertTrue(payload["is_synthetic"], path)

        status, channels = self._request(
            "GET", "/api/v1/spacecraft/ORBIT-SYNTH-01/channels"
        )
        self.assertEqual(status, 200)
        self.assertGreater(len(channels["channels"]), 0)
        channel_id = channels["channels"][0]["id"]

        status, telemetry = self._request(
            "GET",
            f"/api/v1/spacecraft/ORBIT-SYNTH-01/channels/{channel_id}/telemetry",
        )
        self.assertEqual(status, 200)
        self.assertEqual(telemetry["telemetry"]["channel_id"], channel_id)
        self.assertTrue(telemetry["telemetry"]["is_synthetic"])
        self.assertNotIn("ground_truth_intervals", json.dumps(telemetry))

    def test_fleet_knowledge_and_assistant_endpoints_are_evidence_grounded(self) -> None:
        status, profile = self._request(
            "GET", "/api/v1/spacecraft/ORBIT-SYNTH-01/knowledge"
        )
        self.assertEqual(status, 200)
        self.assertTrue(profile["is_synthetic"])
        self.assertTrue(profile["facts"])
        self.assertTrue(all(fact["source_id"] for fact in profile["facts"]))

        status, fleet = self._request("GET", "/api/v1/fleet/summary")
        self.assertEqual(status, 200)
        self.assertEqual(fleet["spacecraft_count"], 6)
        self.assertTrue(fleet["is_synthetic"])
        self.assertIn("not inferred", fleet["cross_spacecraft_causality"])

        status, answer = self._request(
            "POST",
            "/api/v1/assistant/query",
            {"query": "What is happening to ORBIT-SYNTH-01?"},
        )
        self.assertEqual(status, 200)
        self.assertTrue(answer["is_synthetic"])
        self.assertEqual(answer["provider"], "deterministic_rule_based")
        self.assertTrue(answer["tool_calls"])
        self.assertEqual(answer["tool_calls"][0]["name"], "get_spacecraft_profile")
        self.assertTrue(answer["references"])
        self.assertTrue(answer["observed_facts"])
        self.assertNotIn("ground_truth_intervals", json.dumps(answer))

        status, channel_answer = self._request(
            "POST",
            "/api/v1/assistant/query",
            {"query": "Show evidence for EPS-BUS-V on ORBIT-SYNTH-01"},
        )
        self.assertEqual(status, 200)
        self.assertIn("EPS-BUS-V", json.dumps(channel_answer["references"]))

    def test_unknown_spacecraft_and_invalid_assistant_queries_are_explicit(self) -> None:
        status, error = self._request(
            "POST",
            "/api/v1/analysis/run",
            {"spacecraft_id": "ORBIT-SYNTH-99"},
        )
        self.assertEqual(status, 404)
        self.assertEqual(error["error"]["code"], "SPACECRAFT_NOT_FOUND")

        status, error = self._request(
            "POST", "/api/v1/assistant/query", {"query": "  "}
        )
        self.assertEqual(status, 400)
        self.assertEqual(error["error"]["code"], "INVALID_PARAMETER")

        status, answer = self._request(
            "POST",
            "/api/v1/assistant/query",
            {"query": "What is happening to ORBIT-SYNTH-99?"},
        )
        self.assertEqual(status, 200)
        self.assertTrue(answer["unknowns"])
        self.assertIn("not present", answer["answer"])

    def test_assistant_requires_spacecraft_context_and_limits_knowledge_scope(self) -> None:
        status, answer = self._request(
            "POST", "/api/v1/assistant/query", {"query": "What is happening?"}
        )
        self.assertEqual(status, 200)
        self.assertFalse(answer["observed_facts"])
        self.assertIn("No spacecraft context", answer["unknowns"][0])
        self.assertFalse(answer["tool_calls"])

        status, answer = self._request(
            "POST",
            "/api/v1/assistant/query",
            {"query": "Find component relationships for ORBIT-SYNTH-01"},
        )
        self.assertEqual(status, 200)
        self.assertIn(
            "search_registered_knowledge",
            [call["name"] for call in answer["tool_calls"]],
        )
        self.assertTrue(
            any("engineering documents" in note for note in answer["unknowns"])
        )

        status, answer = self._request(
            "POST",
            "/api/v1/assistant/query",
            {"query": "Compare synthetic anomaly burden across the fleet"},
        )
        self.assertEqual(status, 200)
        self.assertIn("6 spacecraft", answer["answer"])

    def test_assistant_channel_and_missing_fact_routing(self) -> None:
        status, known_channel = self._request(
            "POST",
            "/api/v1/assistant/query",
            {"query": "Show telemetry evidence for EPS-BUS-V on ORBIT-SYNTH-01"},
        )
        self.assertEqual(status, 200)
        channel_refs = [
            reference["id"]
            for reference in known_channel["references"]
            if reference["type"] == "telemetry_channel"
        ]
        self.assertEqual(channel_refs, ["EPS-BUS-V"])

        unknown_channel_queries = (
            "Show evidence for NO-SUCH-CHANNEL on ORBIT-SYNTH-01",
            "Show telemetry evidence for NO-SUCH-CHANNEL on ORBIT-SYNTH-01",
            "Show EPS telemetry for NO-SUCH-CHANNEL on ORBIT-SYNTH-01",
        )
        for query in unknown_channel_queries:
            with self.subTest(query=query):
                status, response = self._request(
                    "POST", "/api/v1/assistant/query", {"query": query}
                )
                self.assertEqual(status, 200)
                self.assertIn("NO-SUCH-CHANNEL", response["unknowns"][0])
                self.assertIn("no telemetry was retrieved", response["answer"])
                self.assertFalse(response["observed_facts"])
                self.assertNotIn(
                    "get_telemetry_summary",
                    [call["name"] for call in response["tool_calls"]],
                )

        status, missing_launch_date = self._request(
            "POST",
            "/api/v1/assistant/query",
            {"query": "What is the launch date of ORBIT-SYNTH-01?"},
        )
        self.assertEqual(status, 200)
        self.assertIn("launch date is unavailable", missing_launch_date["answer"])
        self.assertIn("not a negative finding", missing_launch_date["answer"])
        self.assertFalse(missing_launch_date["observed_facts"])
        self.assertNotIn(
            "investigate_anomaly",
            [call["name"] for call in missing_launch_date["tool_calls"]],
        )
        self.assertTrue(
            any(reference["type"] == "knowledge_source" for reference in missing_launch_date["references"])
        )

        status, summary = self._request(
            "POST",
            "/api/v1/assistant/query",
            {"query": "Summarize ORBIT-SYNTH-01"},
        )
        self.assertEqual(status, 200)
        self.assertTrue(summary["observed_facts"])
        self.assertIn(
            "investigate_anomaly", [call["name"] for call in summary["tool_calls"]]
        )

        status, ambiguous = self._request(
            "POST",
            "/api/v1/assistant/query",
            {"query": "What do you think about ORBIT-SYNTH-01?"},
        )
        self.assertEqual(status, 200)
        self.assertIn("clarify", ambiguous["answer"].casefold())
        self.assertFalse(ambiguous["observed_facts"])
        self.assertNotIn(
            "investigate_anomaly", [call["name"] for call in ambiguous["tool_calls"]]
        )

        status, unknown_spacecraft = self._request(
            "POST",
            "/api/v1/assistant/query",
            {"query": "What is happening to ORBIT-SYNTH-99?"},
        )
        self.assertEqual(status, 200)
        self.assertIn("not present", unknown_spacecraft["answer"])


if __name__ == "__main__":
    unittest.main()
