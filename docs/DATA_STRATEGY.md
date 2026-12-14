# ORBIT — Data Strategy

Status: Pending dataset validation.

*Note: Procedures, storage choices, and candidate evaluations below are **proposed** for the initial prototype. No final dataset has been selected or validated yet.*

## Data Sources

- **Intended Initial Provider:** NASA (National Aeronautics and Space Administration) is the intended data provider for ORBIT's initial telemetry prototype.
- **Candidate Datasets:**
  - **NASA SMAP (Soil Moisture Active Passive):** Candidate spacecraft telemetry dataset; requires validation of channel structure, anomaly annotations, and licensing before selection.
  - **NASA MSL (Mars Science Laboratory / Curiosity Rover):** Candidate spacecraft/rover telemetry dataset; requires validation of channel structure, anomaly annotations, and licensing before selection.
- **Authoritative Repositories & Documentation:** Candidate datasets will be sourced only from official NASA repositories, peer-reviewed NASA-affiliated publications, or verified institutional archives (e.g., NASA Open Data Portal, NASA Planetary Data System, or official NASA-published benchmark repositories). Third-party mirrors will not be treated as authoritative without checksum verification against an official source.

## Dataset Selection

### Selection Criteria
Each candidate dataset will be evaluated against five criteria before selection:
1. **Telemetry Channels & Time-Series Structure:** Presence of multi-channel or well-structured time-series telemetry with clear channel identifiers, timestamps, and physical/engineering units.
2. **Anomaly Labels or Event Annotations:** Availability of documented anomaly intervals, incident labels, or expert annotations suitable for evaluation.
3. **Dataset Size & Accessibility:** Manageable size for local/workstation prototype experimentation and open, unambiguous research licensing.
4. **Documentation & Provenance:** Availability of official schema documentation, mission context, and clear provenance.
5. **Suitability for Reproducible Experiments:** Ability to define deterministic train/validation/test splits without hidden data leakage.

### Selection Process
The final dataset will be selected only after a structured validation review:
1. Inspect official dataset documentation and metadata (without bulk downloading during planning).
2. Verify schema, channel definitions, label definitions, and licensing.
3. Document the evaluation results and record the formal selection in `docs/DECISIONS.md` for approval.

## Data Ingestion

- **Controlled & Reproducible Ingestion [Proposed]:** Ingestion will be executed via a deterministic, scriptable pipeline that reads raw source files in read-only mode.
- **Metadata Capture:** Every ingested dataset will record:
  - Authoritative source URL and repository identifier.
  - Dataset version or release tag.
  - Retrieval date and operator/environment metadata.
  - Cryptographic file checksums (e.g., SHA-256) for all raw files.
- **Planning Constraint:** Large datasets will not be downloaded unnecessarily during the planning phase.

## Data Validation

All ingested telemetry will pass automated validation before processing:
- **Schema & Type Integrity:** Verify expected columns, data types, channel identifiers, and unit consistency.
- **File Integrity:** Verify file readability, non-zero size, and SHA-256 checksums against recorded manifests.
- **Timestamp Checks:** Check for monotonic timestamp ordering, duplicate timestamps, and timezone/epoch consistency.
- **Sampling & Value Checks:** Flag inconsistent sampling intervals, missing values (`NaN`/`null`), infinite values, and out-of-range sensor artifacts.
- **Failure Handling:** Validation failures will be logged with exact file, channel, and timestamp details; corrupted records will be isolated rather than silently dropped.

## Data Processing

- **Parsing & Cleaning [Proposed]:** Convert raw telemetry into standardized, typed time-series tables; record any imputation, resampling, or artifact filtering in transformation logs.
- **Normalization & Windowing [Proposed]:** Apply scaling/normalization and sliding-window segmentation using parameters fitted **only** on the training split.
- **Feature Extraction [Proposed]:** Compute interpretable statistical or domain-relevant features (e.g., rolling statistics, rate of change) alongside raw values.
- **Train / Validation / Test Separation:**
  - Use **chronological (temporal) splits** rather than random shuffling to reflect operational telemetry analysis.
  - **Temporal Leakage Prevention:** Ensure no future observations, rolling-window statistics, or normalization parameters from validation/test periods leak into training.
  - **Label Leakage Prevention:** Ensure anomaly labels or post-incident annotations are never used as input features or normalization criteria.

## Data Storage

- **Raw & Processed Telemetry — Apache Parquet [Proposed]:**
  - Prefer **Parquet** over CSV for processed telemetry due to columnar compression, schema enforcement, and faster analytical slicing.
  - Retain original raw files (e.g., CSV/JSON/binary) unmodified in a read-only raw zone for provenance.
- **Metadata & Results — PostgreSQL [Proposed]:**
  - Store dataset manifests, checksums, preprocessing configurations, experiment parameters, detected anomaly intervals, and evidence report metadata.
- **Prototype Scope:** File-based Parquet storage paired with a single PostgreSQL instance avoids premature distributed storage or specialized time-series database overhead.

## Data Provenance

Every analytical output will be traceable through an end-to-end provenance chain:
- **Dataset Version:** Linked to raw file checksums, source URL, and retrieval date.
- **Transformation Lineage:** Ordered log of preprocessing steps, library versions, and parameter values.
- **Experiment & Model Version:** Git commit hash, configuration file, random seeds, and split boundaries.
- **Report Linkage:** Every anomaly finding and report will reference the exact dataset version, experiment ID, channel IDs, and timestamp range.

## Data Quality

Measurable data quality checks will be computed and reported per dataset and channel (without inventing target thresholds prior to dataset inspection):
- **Completeness:** Percentage of expected timestamps present per channel; count and duration of missing-data gaps.
- **Consistency:** Rate of duplicate timestamps, out-of-order records, and sampling-interval variance.
- **Validity:** Count of non-numeric, infinite, or out-of-range values.
- **Label Clarity:** Explicitly distinguish **unlabeled or missing-label intervals** from **verified normal behaviour** so unlabeled anomalies are not mistakenly treated as confirmed normal baselines.

## Dataset Limitations

The following potential limitations will be evaluated during dataset validation (none are claimed for any specific dataset until verified):
- **Class Imbalance:** Spacecraft anomalies are typically rare relative to nominal operations, which can skew naive accuracy metrics.
- **Limited or Incomplete Anomaly Labels:** Reference datasets may lack exhaustive labels for all subtle or compound anomalies.
- **Synthetic or Simulated Data:** Some benchmark datasets may include simulated anomalies or downsampled telemetry that differ from flight-representative behaviour.
- **Mission-Specific Behaviour:** Telemetry patterns, operational modes, and fault signatures are specific to a spacecraft's design and mission phase.
- **Sampling & Resolution Limitations:** Coarse sampling rates or missing channels may obscure fast transient events.
- **Generalization Risks:** Models validated on a single NASA dataset cannot be assumed to generalize across other spacecraft or missions without independent validation.
