# ORBIT — Implementation Plan

Status: Not approved.

*Note: All phases, sequences, and milestones below are **proposed** and remain pending project-owner approval in `docs/DECISIONS.md`. No application code, models, or services may be implemented until explicitly authorized.*

## Development Phases

### Phase 0: Planning, Candidate Evaluation & Approvals (Current)
- **Activities:** Finalize planning documents, evaluate candidate NASA telemetry datasets (e.g., SMAP/MSL candidates, neither pre-selected) against `docs/DATA_STRATEGY.md` criteria and document their suitability, review pending ADRs in `docs/DECISIONS.md`, and obtain separate project-owner approvals for:
  1. **Dataset Selection & Licensing** (explicit approval of the selected NASA dataset and its licensing).
  2. **Architecture & Technology Stack** (modular monolith, Python, FastAPI, Parquet, PostgreSQL, Next.js, TypeScript).
  3. **Research & Product Scope** (`RQ-1`–`RQ-5` and `FR-1`–`FR-8`).
- **Prerequisites:** Completed drafts of `PROJECT_OVERVIEW.md`, `REQUIREMENTS.md`, `ARCHITECTURE.md`, `DATA_STRATEGY.md`, `RESEARCH_PLAN.md`, and `DECISIONS.md`.
- **Blockers:** Missing candidate dataset evaluation or missing project-owner approval on any of the three decision tracks above.

### Phase 1: Dataset Acquisition, Validation & Ingestion Prototype [Proposed]
- **Activities:** Acquire the approved NASA dataset; record provenance metadata (source URL, retrieval date, file size, and local SHA-256 hash) for every acquired file; compare against authoritative provider checksums when available (and explicitly record the limitation when unavailable); implement read-only ingestion, schema/data validation checks, and the **mandatory Phase 1 verification audit (`DEC-M1`–`DEC-M7`)**: verify varying per-channel `num_values` and absence of shared clock metadata, audit `labeled_anomalies.csv` for duplicate rows (`P-2`), overlaps, and bounds, verify `train` length for 80/20 split + purge gap, verify discrete index ordering, `{0, 1}` command integrity, `[-1, 1]` scaling bounds, `NaN`/`Inf`, and `num_values == len(test)`, and preserve $\mathcal{G}_{\text{orig}}$ ($M_{\text{orig}}$) alongside coalesced $\mathcal{G}$ ($M$).
- **Prerequisites:** **Explicit project-owner approval for the selected dataset and licensing** (Phase 0); verified authoritative NASA dataset access.
- **Blockers:** Unverified dataset schemas, missing provenance metadata, or unclear licensing.

### Phase 2: Baseline Research & Preprocessing Pipeline [Proposed]
- **Activities:** Implement deterministic preprocessing (train-only robust re-standardization on `col 0` with leakage caveat, chronological 80/20 `train` split with purge gap $\Delta_{\text{purge}}$, leakage checks) and **Parquet** storage for telemetry and analytical datasets; implement and benchmark the `B0a`–`B6` baseline suite (`DEC-M7`, paired telemetry-only vs. strictly lagged `Ridge-ARX` per `DEC-M6`) using $\tau_{\text{quant}}(\alpha)$ calibration (`DEC-M3`), separated Raw/Causal/Offline grouping (`DEC-M4`), and the Three-Stage Exact Integer Matching protocol (`DEC-M5`, PA banned) per `docs/RESEARCH_PLAN.md`.
- **Prerequisites:** Phase 1 dataset validation checkpoint passed. *(Note: PostgreSQL is not required to begin Phase 2 baseline research.)*
- **Blockers:** Incomplete anomaly labels or unresolved data quality issues.

### Phase 3: Backend Modular Monolith & Metadata Store Integration [Proposed]
- **Activities:** Implement the proposed modular monolith backend (Python/FastAPI), **PostgreSQL** metadata/experiment/results store, detection/analysis orchestration, and evidence-based report generation with read-only analytical endpoints.
- **Prerequisites:** Phase 2 baseline benchmarks; **Architecture & Technology Stack approval** (including PostgreSQL and API strategy).
- **Blockers:** Unapproved API authentication or database schema decisions.

### Phase 4: Frontend Integration & Visualization [Proposed]
- **Activities:** Implement the proposed Next.js/TypeScript dashboard for time-series inspection, anomaly interval overlays, severity/confidence display, and evidence report review.
- **Prerequisites:** Phase 3 API endpoints stabilized and documented (OpenAPI); frontend and visualization library approval.
- **Blockers:** Unresolved visualization library selection.

### Phase 5: End-to-End Evaluation & Prototype Release [Proposed]
- **Activities:** Execute full reproducibility, scientific, and software validation; document known limitations; tag internal research prototype release.
- **Prerequisites:** Phases 1–4 complete and all validation checkpoints passed.
- **Blockers:** Unresolved reproducibility failures or safety-boundary violations.

## Module Dependencies

1. **Ingestion & Validation** → Independent foundation (depends only on approved dataset manifest).
2. **Preprocessing & Feature Pipeline** → Depends on **Ingestion & Validation** and **Parquet** analytical storage.
3. **Anomaly Detection Engine** → Depends on **Preprocessing & Feature Pipeline** and versioned experiment configurations (local manifests in Phase 2; **PostgreSQL** in Phase 3+).
4. **Incident & Evidence Analyzer** → Depends on **Anomaly Detection Engine** outputs and **Preprocessing** baselines.
5. **API Layer** → Depends on **Storage Layer (Parquet + PostgreSQL)**, **Detection Engine**, and **Incident & Evidence Analyzer**.
6. **Frontend Visualization UI** → Depends on **API Layer** contracts.

## Implementation Sequence

1. **Approve Decisions:** Separately approve Dataset Selection/Criteria, Architecture/Tech Stack, and Research/Product Scope in `docs/DECISIONS.md`.
2. **Data Foundation:** Build Ingestion + Validation + Parquet telemetry storage.
3. **Research Core:** Build Preprocessing + Baseline Detectors + Evaluation harness (point-level and event-level metrics) with reproducible local experiment logs.
4. **Backend & Metadata Store:** Build PostgreSQL metadata/results store + Incident/Evidence Analyzer + FastAPI read-only endpoints + auth/validation.
5. **UI & Integration:** Build Next.js/TypeScript dashboard + connect to API + run end-to-end tests.

## Validation Strategy

- **Data Validation Checkpoints:**
  - Every acquired dataset file has a recorded source URL, retrieval date, file size, and local SHA-256 hash, compared against authoritative provider checksums when available (with unavailability explicitly logged).
  - 100% of ingested files pass schema and data-integrity checks.
  - Chronological split verification confirming zero temporal or label leakage.
- **Scientific Validation Checkpoints:**
  - Deterministic reproducibility: identical dataset + config + seed yields identical anomaly intervals and metrics.
  - Every reported anomaly includes traceable channel IDs, timestamp ranges, uncertainty/confidence, and explicit distinction from confirmed failures.
- **Software Validation Checkpoints:**
  - Unit and integration tests for ingestion, preprocessing, detection, and API input validation.
  - Static/runtime verification confirming zero spacecraft commanding or external actuation interfaces.

## Release Milestones

- **M1 — Planning & Dataset Selection Approved [Pending]:**
  - All required planning documents (`PROJECT_OVERVIEW.md`, `REQUIREMENTS.md`, `ARCHITECTURE.md`, `DATA_STRATEGY.md`, `RESEARCH_PLAN.md`, `DECISIONS.md`) must be completed and reviewed.
  - Candidate NASA datasets must be evaluated and documented.
  - Required project-owner approvals (including explicit approval of the selected initial NASA dataset and its licensing) must be recorded in `docs/DECISIONS.md`.
  - *(Phase 1 dataset acquisition and validation happen after M1.)*
- **M2 — Reproducible Baseline Benchmark:**
  - Preprocessing pipeline and Parquet analytical storage validated with zero temporal/label leakage.
  - Baseline detectors running deterministically with reproducible benchmark results (`PR-AUC`, event-level `F1`, `FPR`, detection delay where applicable) recorded.
  - Dataset and baseline limitations documented.
- **M3 — Backend & Evidence API Complete:**
  - PostgreSQL metadata/results store and FastAPI read-only endpoints operational.
  - API unit, input-validation, and authentication tests passed.
  - Evidence-based report generation verified against traceability requirements.
- **M4 — Integrated Research Prototype:**
  - Next.js/TypeScript dashboard connected to backend API.
  - End-to-end API and frontend integration tests passed.
  - Full reproducibility, safety-boundary, and known-limitations documentation verified.
