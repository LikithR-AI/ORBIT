# ORBIT — End-to-End Integration & Reliability Testing

> **Status:** Synthetic-Data MVP (`ADR-0005`). All integration tests validate deterministic synthetic spacecraft telemetry and **do not** represent empirical NASA SMAP/MSL validation.

## Pipeline Stages Tested

1. `SyntheticTelemetryEngine` (`backend/synthetic/`)
2. `PreprocessingPipeline` (`backend/preprocessing/`)
3. `StatisticalThresholdDetector` / `RobustMadDetector` / `CausalChangeDetector` (`backend/detection/`)
4. `IncidentEngine` (`backend/incidents/`)
5. `SubsystemHealthAssessor` (`backend/health/`)
6. `IncidentReasoningEngine` (`backend/reasoning/`)
7. `OrbitApiService` & `ThreadingHTTPServer` (`backend/api/`)

## Scenario Coverage (`tests/integration/test_end_to_end.py`)

- **Scenario A (Nominal Spacecraft):** `enable_anomalies=False` produces 0 detections, 0 incidents, and `HEALTHY` overall status.
- **Scenario B & C (Multi-Anomaly & Cross-Subsystem):** Validates `CRITICAL` overall status, cross-channel/cross-subsystem grouping, and per-channel pattern attribution (`ADCS-GYRO-X` $\to$ `point_spike`, `EPS-BUS-V` $\to$ `sustained_step_shift`).
- **Scenario D (Uncertain / `UNKNOWN` Health):** Missing channel coverage yields `HealthStatus.UNKNOWN` without fabricating `HEALTHY`.
- **Provenance & Ground-Truth Isolation:** Verifies `is_synthetic=True`, `nasa_smap_msl_compatible=False`, absence of `ground_truth_intervals` in API responses, and identical detector outputs when `ground_truth_intervals` are stripped.
- **Determinism & Concurrency:** Verifies identical `(config, seed)` produces identical outputs and concurrent HTTP `POST`/`GET` requests do not corrupt in-memory run storage.

## Running All Test Suites

```bash
python3 -m unittest discover -s tests/synthetic -v
python3 -m unittest discover -s tests/preprocessing -v
python3 -m unittest discover -s tests/detection -v
python3 -m unittest discover -s tests/incidents -v
python3 -m unittest discover -s tests/health -v
python3 -m unittest discover -s tests/reasoning -v
python3 -m unittest discover -s tests/api -v
python3 -m unittest discover -s tests/integration -v
```
