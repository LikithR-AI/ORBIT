# ORBIT — System Architecture

Status: Synthetic-Data MVP authorized (`ADR-0005`); full NASA-dataset architecture pending empirical phase.

*Note: All components, data flows, and technology choices described below are **proposed** for the initial NASA-based telemetry research prototype and remain pending formal architecture approval.*

## Architecture Principles

- **Modular Design:** Structure the system as a cohesive modular monolith with clean internal interfaces, avoiding premature microservices or distributed complexity.
- **Separation of Concerns:** Isolate data ingestion, validation/preprocessing, anomaly detection, incident/evidence analysis, storage, API, and UI layers so each can be tested and evolved independently.
- **Evidence-Based Analysis:** Every anomaly flag, severity score, or health summary must link directly to underlying telemetry intervals, channel IDs, and analytical parameters.
- **Reproducibility:** Enforce deterministic execution via versioned configurations, fixed random seeds, immutable raw datasets, and provenance tracking.
- **Explainability:** Surface human-interpretable features, deviation metrics, confidence/uncertainty indicators, and method limitations alongside any model output.
- **Human Oversight:** Design all workflows for human-in-the-loop review; the system never executes spacecraft commands or autonomous operational actions.

## System Context

ORBIT operates as an offline, research-oriented analytical platform rather than a real-time spacecraft control system.

- **Users:** Spacecraft operations engineers, subsystem engineers, and aerospace AI researchers interact with ORBIT through a web-based analytical interface (and optional CLI/API for batch experiments).
- **External Inputs:** Validated NASA historical telemetry datasets (read-only) and associated mission/channel metadata.
- **Core System:** Ingests and validates telemetry, persists processed time-series and experiment metadata, runs anomaly detection and correlation engines, and serves evidence-backed results to the visualization layer.
- **Boundaries:** No live telemetry links, no flight-control interfaces, and no external commanding capabilities exist.

## Component Architecture

The proposed initial architecture uses a **modular monolith** pattern for the backend paired with a decoupled frontend:

1. **Telemetry Ingestion & Validation Service (Module):** Reads raw NASA dataset files, verifies schemas, and writes immutable raw/validated artifacts.
2. **Preprocessing & Feature Pipeline (Module):** Cleans, aligns, and normalizes time-series data while logging all transformations.
3. **Anomaly Detection Engine (Module):** Executes reproducible statistical or ML-based detectors on preprocessed telemetry, outputting intervals, severity, and confidence/uncertainty metrics.
4. **Incident & Evidence Analyzer (Module):** Aggregates channel-level anomalies into subsystem summaries, groups correlated events, and compiles structured evidence reports.
5. **Storage Layer:**
   - **Time-Series & Artifact Store:** Columnar files (e.g., Parquet) for efficient analytical reads of telemetry channels.
   - **Metadata & Results Store:** Relational database (e.g., PostgreSQL) for dataset provenance, experiment configurations, anomaly records, and report metadata.
6. **API Layer:** RESTful HTTP API exposing datasets, telemetry slices, anomaly findings, and evidence reports.
7. **Frontend Visualization UI:** Interactive web dashboard for time-series inspection, anomaly overlays, and evidence review.

## Data Flow

1. **Ingestion:** Raw NASA telemetry files are loaded in read-only mode; dataset provenance (source, version, checksum) is recorded.
2. **Validation & Preprocessing:** Schema, timestamp ordering, units, and missing-value checks run. Validated time series are written to columnar storage; transformation logs are stored in the metadata database.
3. **Detection:** The Anomaly Detection Engine reads preprocessed telemetry using a versioned experiment configuration and fixed seed, producing candidate anomaly intervals with severity and uncertainty scores.
4. **Analysis & Correlation:** The Incident & Evidence Analyzer groups related anomalies, computes supporting evidence (contributing channels, baseline deviations), and generates a structured report.
5. **Presentation:** The API serves time-series slices, anomaly intervals, and evidence reports to the Frontend UI, where engineers inspect plots, review confidence/limitations, and validate findings.

## Module Responsibilities

| Module | Primary Responsibility | Key Boundary / Constraint |
| :--- | :--- | :--- |
| **Ingestion** | Parse raw datasets, verify checksums/schemas, record provenance. | Never modifies raw source files. |
| **Preprocessing** | Handle missing values, resampling, normalization, and quality flags. | Must log every transformation for reproducibility. |
| **Detection** | Run deterministic anomaly detection algorithms; output scores & intervals. | Must output uncertainty/confidence; no opaque-only flags. |
| **Analysis** | Correlate anomalies, assess subsystem health, build evidence reports. | Must distinguish abnormal behaviour from confirmed failures. |
| **Storage** | Persist telemetry (columnar) and metadata/results (relational). | Enforces read-only raw data and versioned experiment records. |
| **API** | Validate requests, serve telemetry/results, enforce access controls. | Read-only analytical endpoints; no commanding endpoints. |
| **Frontend** | Render time-series charts, anomaly overlays, and evidence views. | Presents uncertainty and limitations clearly to users. |

## Technology Decisions

All technology selections below are **proposed (pending approval)**:

- **Backend Language — Python [Proposed]:** Standard ecosystem for scientific computing, telemetry processing, and reproducible ML research.
- **API Framework — FastAPI [Proposed]:** Lightweight, typed Python web framework with automatic OpenAPI schema generation and strong input validation (Pydantic).
- **Time-Series / Analytical Storage — Apache Parquet [Proposed]:** Efficient columnar storage for large multi-channel time-series datasets without requiring a separate specialized time-series database in the prototype phase.
- **Metadata & Results Database — PostgreSQL [Proposed]:** Reliable relational store for dataset provenance, experiment configs, anomaly records, and report metadata.
- **Frontend Framework — Next.js & TypeScript [Proposed]:** Structured, type-safe web application framework suitable for interactive engineering dashboards.
- **Visualization Libraries — Plotly / ECharts / Recharts (TBD) [Proposed]:** To be evaluated based on multi-channel time-series performance and interactive zoom/overlay support.

## Security

- **Secrets Management:** Store database credentials and API keys in environment variables or a local secrets manager; never commit secrets to version control.
- **API Authentication & Access Control:** Enforce token-based authentication (e.g., JWT or API keys) on API endpoints, even in local/research deployments, with role-based separation between read-only reviewers and experiment runners.
- **Input Validation:** Strictly validate all API query parameters, file paths, and experiment configurations using typed schemas to prevent injection or path-traversal issues.
- **Data Integrity:** Verify checksums on ingested NASA datasets and enforce immutable raw data storage so analytical results remain traceable to unmodified source data.

## Scalability

The modular monolith is intentionally sized for the initial prototype while preserving clean upgrade paths:
- **Dataset Size:** Columnar Parquet storage and chunked/windowed processing allow larger mission segments to be analysed without loading entire datasets into memory.
- **Additional Missions:** Isolating dataset-specific parsers in the Ingestion module enables future mission formats to be added without altering Detection, Analysis, or UI modules.
- **Compute Scaling:** If future workloads outgrow single-node execution, the Detection and Preprocessing modules can be extracted into background worker queues without rewriting core analytical logic.

## Deployment Strategy

- **Local Development & Testing [Proposed]:** Containerized local environment (e.g., Docker Compose) running the FastAPI backend, PostgreSQL, local Parquet/artifact volume, and Next.js frontend, enabling reproducible setup across developer workstations.
- **Future Deployment Options [Pending Validation]:** Once validated, the prototype could be deployed to an internal research server or isolated cloud environment. Production mission deployment is explicitly out of scope for the current phase and would require separate flight-qualification, security, and reliability engineering.
