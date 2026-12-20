"""Service-level tests for the full synthetic ML experiment API contract."""

from __future__ import annotations

import unittest

from backend.api.models import MLExperimentRequest
from backend.api.service import OrbitApiService


class TestMLExperimentService(unittest.TestCase):
    def test_run_and_retrieve_experiment(self) -> None:
        service = OrbitApiService()
        report = service.run_ml_experiment(MLExperimentRequest(seed=11))
        self.assertTrue(report["is_synthetic"])
        self.assertEqual(report["status"], "COMPLETED_SYNTHETIC_ONLY")
        self.assertEqual(len(report["algorithms"]), 10)
        self.assertEqual(
            service.get_ml_experiment(report["experiment_id"]),
            report,
        )
        self.assertTrue(all("ground_truth_intervals" not in row for row in report["per_channel"]))

    def test_same_seed_is_reproducible(self) -> None:
        first = OrbitApiService().run_ml_experiment(MLExperimentRequest(seed=12))
        second = OrbitApiService().run_ml_experiment(MLExperimentRequest(seed=12))
        self.assertEqual(first, second)


if __name__ == "__main__":
    unittest.main()
