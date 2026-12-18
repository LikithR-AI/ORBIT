# ORBIT — System Requirements

Status: Synthetic-Data MVP authorized (`ADR-0005`); real NASA dataset requirements deferred.

## Functional Requirements

*Note: Requirements marked **[Confirmed]** are mandatory for the initial prototype. Requirements marked **[Proposed]** are candidate capabilities subject to planning approval.*

- **FR-1 Telemetry Data Ingestion [Confirmed]:** The system shall ingest historical spacecraft telemetry from a validated NASA dataset, preserving channel identifiers, timestamps, units, and dataset provenance metadata.
- **FR-2 Data Validation and Preprocessing [Confirmed]:** The system shall validate ingested telemetry for schema conformance, missing values, timestamp ordering, and out-of-range artifacts, logging all preprocessing transformations applied.
- **FR-3 Time-Series Visualization [Confirmed]:** The system shall render interactive or inspectable time-series plots of selected telemetry channels, overlaying detected anomaly intervals and reference baselines.
- **FR-4 Anomaly Detection [Confirmed]:** The system shall detect anomalous telemetry segments using documented, reproducible analytical or machine learning methods without modifying raw input data.
- **FR-5 Anomaly Severity and Confidence Reporting [Confirmed]:** For each detected anomaly, the system shall report a severity level, a confidence or uncertainty indicator, and the distinction between abnormal telemetry behaviour and a confirmed failure.
- **FR-6 Subsystem Health Assessment [Proposed]:** The system shall aggregate channel-level anomalies into subsystem-level health summaries with explicit attribution to underlying telemetry evidence.
- **FR-7 Incident Grouping and Correlation [Proposed]:** The system shall group temporally or functionally related anomalies into candidate incidents and highlight cross-channel correlations for engineer review. *(Per `DEC-M1`, on SMAP/MSL—pending Phase 1 verification of independent channel files and absence of shared clock metadata—`FR-7` is scoped to within-channel temporal grouping and command-conditioned detection (`Ridge-ARX`); cross-channel correlation is deferred until a time-synchronized multivariate dataset is validated.)*
- **FR-8 Evidence-Based Analysis Reports [Confirmed]:** The system shall generate structured analysis reports linking every finding to specific telemetry intervals, channel values, analytical method parameters, and known limitations.

## Non-Functional Requirements

- **NFR-1 Reliability [Confirmed]:** Data ingestion, preprocessing, and analysis pipelines shall handle malformed or incomplete records gracefully by logging errors and halting or isolating affected records rather than producing silent failures.
- **NFR-2 Reproducibility [Confirmed]:** Given identical input data, configuration, and random seeds, anomaly detection and reporting workflows shall produce deterministic, reproducible outputs.
- **NFR-3 Explainability [Confirmed]:** Every anomaly flag and summary shall expose human-interpretable supporting evidence (e.g., contributing channels, deviation metrics, or threshold/model parameters) rather than opaque scores alone.
- **NFR-4 Performance [Proposed]:** Prototype batch analysis shall complete within a practical interactive or researcher-workflow timeframe on standard workstation hardware; specific latency targets will be established after baseline profiling.
- **NFR-5 Maintainability [Confirmed]:** The codebase shall follow a modular architecture separating ingestion, preprocessing, detection, and reporting so individual components can be tested and replaced independently.
- **NFR-6 Security [Confirmed]:** The prototype shall operate on read-only reference datasets with no external network exposure or spacecraft command interfaces.
- **NFR-7 Scalability [Proposed]:** Pipeline interfaces shall be designed to accommodate additional telemetry channels and longer mission segments in future phases without requiring architectural redesign.

## User Requirements

- **UR-1 Telemetry Inspection [Confirmed]:** Engineers and researchers shall be able to select, filter, and inspect raw and preprocessed telemetry time series alongside dataset metadata.
- **UR-2 Anomaly Understanding [Confirmed]:** Engineers and researchers shall be able to view why an interval was flagged, including its severity, confidence/uncertainty, and contributing channels.
- **UR-3 Evidence Review [Confirmed]:** Engineers and researchers shall be able to trace every reported finding back to the exact telemetry timestamps, values, and analytical configuration used to generate it.

## System Constraints

- Initial development shall use a validated NASA telemetry dataset as its reference data source.
- The system is strictly a research prototype, not a production spacecraft operations or flight control system.
- The system shall have no capability to transmit or execute real spacecraft commands.
- Real-time or near-real-time processing shall not be assumed or claimed unless explicitly validated in a future phase.
- All AI-assisted or statistical hypotheses shall require human-in-the-loop review and shall not be presented as verified facts.

## Acceptance Criteria

- **AC-1 Provenance & Validation:** 100% of ingested telemetry records retain dataset provenance metadata, and all schema or missing-data anomalies are logged prior to analysis.
- **AC-2 Reproducibility:** Re-running an analysis workflow with the same dataset, configuration, and seed produces identical anomaly intervals and report outputs.
- **AC-3 Evidence Traceability:** Every anomaly and report finding includes traceable references to specific channel IDs, timestamp ranges, and uncertainty/confidence indicators.
- **AC-4 Non-Destructive Processing:** Raw telemetry files remain unmodified after ingestion and preprocessing.
- **AC-5 Safety Boundary:** Static and runtime checks confirm the absence of spacecraft commanding or external actuation interfaces.
- **AC-6 Evaluation Integrity (`DEC-M2`–`DEC-M6`):** Evaluation pipelines prohibit Point Adjustment (PA), separate Causal (Mode A) from Offline (Mode B) grouping results, preserve and dual-report original ($M_{\text{orig}}$) and coalesced ($M$) ground-truth event counts, and enforce strictly lagged ($\ell \ge 1$) command conditioning.

## Out of Scope

- Autonomous spacecraft control or closed-loop commanding.
- Unvalidated predictive claims (e.g., unverified remaining useful life or failure forecasting).
- Production mission deployment or flight-qualified operations.
- Unsupported multi-mission capabilities beyond the initial validated NASA dataset.
