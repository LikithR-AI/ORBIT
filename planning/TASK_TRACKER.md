# ORBIT — Task Tracker

## Current Phase

**Synthetic-Data MVP Phase (AUTHORIZED per `ADR-0005`)** — Synthetic-Data MVP implementation is permitted after governance verification. Real NASA dataset acquisition (`ADR-0002`), licensing resolution (`ADR-0003`), and Phase 1B empirical execution (`ADR-0004`) are **deferred** and remain **NOT AUTHORIZED**.

## Completed

- Repository initialization.
- Git initialization.
- Basic project configuration.
- Agent instructions (`AGENTS.md`).
- Initial documentation structure.
- Planning documents drafted and updated with frozen methodology (`DEC-M1`–`DEC-M7`, pending formal project-owner sign-off):
  - `docs/PROJECT_OVERVIEW.md` (drafted, not approved)
  - `docs/REQUIREMENTS.md` (drafted, not approved)
  - `docs/ARCHITECTURE.md` (drafted, not approved)
  - `docs/DATA_STRATEGY.md` (drafted, not approved)
  - `docs/RESEARCH_PLAN.md` (drafted, not approved)
  - `docs/DECISIONS.md` (Phase 1A audit & Decisions A–C recorded; architecture/product/dataset selection pending)
  - `planning/IMPLEMENTATION_PLAN.md` (drafted, not approved)
- Phase 1A audit (upstream metadata, `labeled_anomalies.csv`, audited results CSV, and Telemanom code review) reviewed and accepted subject to qualifications (`ADR-0001` in `docs/DECISIONS.md`).
- Project-owner Decisions A (`NOT AUTHORIZED`), B (`UNRESOLVED`), and C (`AUTHORIZED FOR PREPARATION ONLY`) recorded in `docs/DECISIONS.md` (`ADR-0002`–`ADR-0004`).
- **Synthetic-Data MVP Milestone 1 (`ADR-0005`):** Implemented the deterministic Synthetic Spacecraft Telemetry Engine (`backend/synthetic/`) with `EPS`, `TCS`, `ADCS`, and `COMMS` subsystems, four anomaly scenarios, explicit synthetic provenance, and passing unit tests (`tests/synthetic/test_engine.py`).
- **Synthetic-Data MVP Milestone 2 (`ADR-0005`):** Implemented Telemetry Validation and Preprocessing (`backend/preprocessing/`) with schema/finite/command/bounds validation, channel statistics, train-only normalization (`robust_mad_z`, `zscore`) with zero-scale fallback warnings, and passing unit tests (`tests/preprocessing/test_pipeline.py`).
- **Synthetic-Data MVP Milestone 3 (`ADR-0005`):** Implemented the Anomaly Detection Engine (`backend/detection/`) with `StatisticalThresholdDetector`, `RobustMadDetector`, and `CausalChangeDetector` (strictly causal, no ground-truth leakage), and passing unit tests (`tests/detection/test_detectors.py`).
- **Synthetic-Data MVP Milestone 4 (`ADR-0005`):** Implemented Incident Grouping & Correlation (`backend/incidents/`) with deterministic temporal grouping, cross-channel/subsystem correlation explanations, severity aggregation, and passing unit tests (`tests/incidents/test_incidents.py`).
- **Synthetic-Data MVP Milestone 5 (`ADR-0005`):** Implemented Spacecraft Subsystem Health Assessment (`backend/health/`) with deterministic `HEALTHY`/`DEGRADED`/`CRITICAL`/`UNKNOWN` rules, strict provenance consistency, `UNKNOWN`-over-`HEALTHY` overall aggregation, and passing unit tests (`tests/health/test_assessor.py`).
- **Synthetic-Data MVP Milestone 6 (`ADR-0005`):** Implemented Evidence-Grounded Incident Reasoning (`backend/reasoning/`) with deterministic pattern recognition, categorical evidence-strength scoring, investigative recommendations, and passing unit tests (`tests/reasoning/test_reasoning.py`).
- **Synthetic-Data MVP Milestone 7 (`ADR-0005`):** Implemented Backend HTTP API Integration (`backend/api/`, `docs/API.md`) using Python standard-library `ThreadingHTTPServer`, exposing `/health`, `/api/v1`, `/api/v1/spacecraft`, `/api/v1/analysis/run`, and `/api/v1/analysis/{run_id}`, with passing unit/integration tests (`tests/api/test_api.py`).
- **Synthetic-Data MVP Milestone 8 (`ADR-0005`):** Implemented End-to-End Integration & Reliability testing (`tests/integration/test_end_to_end.py`, `docs/INTEGRATION_TESTING.md`) across all 6 pipeline stages and the HTTP API, with all 8 test suites passing.
- **Synthetic-Data MVP Milestone 9 (`ADR-0005`):** Implemented the zero-dependency Spacecraft Intelligence Dashboard (`frontend/`, `docs/DASHBOARD.md`) with telemetry API extension (`GET /api/v1/analysis/{run_id}/telemetry/{channel_id}`) and configurable CORS.

## In Progress

- **Decision A pre-acquisition investigation (no download):** investigate Kaggle dataset owner/provenance, dataset terms and redistribution permissions, NASA/JPL data usage conditions, and whether the Kaggle mirror provides meaningful integrity evidence.
- **Decision B licensing investigation:** resolve README (`Apache 2.0`) vs. `LICENSE.txt` (`Caltech/JPL BSD-style`) discrepancy and separate repository source-code licensing from dataset licensing.
- **Phase 1B preparation (AUTHORIZED ONLY — documentation/design):**
  - Design the local array-validation checklist.
  - Define integrity checks (distinguishing verified Telemanom code behaviour from unverified array bounds).
  - Prepare empirical sample-feasibility calculations (including `D-12` and `T-9` short implied training lengths per baseline and $\alpha$).
  - Define expected validation outputs and reproducibility records (preserving `P-2` provenance, separating primary aggregates from `P-2` coalesced sensitivity, and distinguishing published `496,444` vs. unique-channel `488,495` counts).
- Final documentation review and project-owner approval preparation for pending Phase 0 tracks.

## Pending

- Explicit authorization for dataset acquisition (currently **NOT AUTHORIZED** per Decision A).
- Resolution of source-code vs. dataset licensing (currently **UNRESOLVED** per Decision B).
- **Phase 1B empirical execution (NOT AUTHORIZED):** downloading or extracting datasets, running empirical array validation (`[-1, 1]` scaling bounds, `NaN`/`Inf`, `{0, 1}` commands, per-channel array lengths, `num_values == len(test)`), and computing local SHA-256 checksums on acquired files.
- Architecture and technology-stack approval.
- Research and product scope approval.
- Subsequent research and implementation phases: **Synthetic-Data MVP** implementation is **AUTHORIZED** per `ADR-0005` (after governance verification); real NASA empirical benchmarking remains **DEFERRED / NOT AUTHORIZED**.

## Blockers

- **Decision A (`NOT AUTHORIZED`):** Dataset download/extraction (Kaggle mirror or original archive) is prohibited; dataset acquisition requires: (1) completion of Decision A's pre-acquisition provenance, terms, NASA/JPL usage, and mirror-integrity investigation, (2) resolution of Decision B's repository-versus-dataset licensing issue, and (3) explicit project-owner authorization.
- **Decision B (`UNRESOLVED`):** Source-code vs. dataset licensing discrepancy (README `Apache 2.0` vs. `LICENSE.txt` `Caltech/JPL BSD-style`) is unresolved; dataset redistribution is prohibited without established permission.
- **Decision C (`ADR-0004` / `ADR-0005`):** Phase 1B empirical execution on real NASA datasets remains blocked/deferred; Synthetic-Data MVP implementation is **AUTHORIZED** per `ADR-0005`.
- **Pending Phase 0 Approvals:** Architecture & Technology Stack and Research & Product Scope approvals remain pending in `docs/DECISIONS.md`.
