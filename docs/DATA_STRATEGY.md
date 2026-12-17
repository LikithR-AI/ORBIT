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
- **Mandatory Phase 1 Local Audit (`DEC-M1`–`DEC-M7`):** Upon authorized dataset acquisition, verify SHA-256 checksums, empirical `train`/`test` min/max/median/MAD/`NaN`/`Inf` distributions (`col 0` and `cols 1..D-1`), `{0, 1}` command-column integrity, `num_values == len(test)`, varying per-channel `num_values` and absence of shared clock metadata, sufficient `train` length for 80/20 split + purge gap $\Delta_{\text{purge}} \ge \max(p_{\max}, W_{\max})$, and `labeled_anomalies.csv` duplicate/overlap/bounds structure (including SMAP `P-2`). Published external claims (e.g., SMAP/MSL `[-1, 1]` test-set pre-scaling and `P-2` duplicate rows) are **unverified locally pending Phase 1 audit**.

## Data Processing

- **Parsing & Cleaning [Proposed]:** Convert raw telemetry into standardized, typed time-series tables; record any imputation, resampling, or artifact filtering in transformation logs.
- **Normalization & Windowing [Proposed]:** Apply train-only robust re-standardization ($\mathcal{D}_{\text{train-fit}}$ median/MAD) on `col 0` for **per-channel numerical conditioning and scale normalization**, **explicitly noting that train-only re-standardization does NOT reverse or remove upstream test-set scaling leakage** if confirmed in Phase 1.
- **Ground-Truth Interval Preservation & Coalescing (`DEC-M2`):** Using inclusive discrete index intervals $[s, e]$, preserve original raw annotation intervals $\mathcal{G}_{\text{orig}}$ ($M_{\text{orig}}$ events) unmodified in provenance metadata. Deterministically coalesce overlapping or adjacent within-channel intervals ($s_b \le e_a + 1$) by interval union into disjoint sorted evaluation intervals $\mathcal{G}$ ($M \le M_{\text{orig}}$ events), recording the exact mapping $\mathcal{G}_{\text{orig}} \mapsto \mathcal{G}$ in the audit manifest and reporting **both** $M_{\text{orig}}$ and $M$.
- **Feature Extraction [Proposed]:** Compute interpretable statistical or domain-relevant features (e.g., rolling statistics, rate of change) alongside raw values.
- **Train / Validation / Test Separation:**
  - Use **chronological (temporal) splits**: reserve a purge gap $N_{\text{purge}} = \Delta_{\text{purge}} \ge \max(p_{\max}, W_{\max})$ between the fitting and calibration segments, then split $N_{\text{eff}} = N_{\text{tr}} - N_{\text{purge}}$ 80/20 into $\mathcal{D}_{\text{train-fit}} = [1, N_{\text{fit}}]$ ($N_{\text{fit}} = \lfloor 0.8 \cdot N_{\text{eff}} \rfloor$), purge gap $[N_{\text{fit}} + 1, N_{\text{fit}} + N_{\text{purge}}]$, and $\mathcal{D}_{\text{train-cal}} = [N_{\text{fit}} + N_{\text{purge}} + 1, N_{\text{tr}}]$ (`DEC-M3`), rather than random shuffling. $N_{\text{eff}} \ge 2$ is only a mathematical non-empty-split condition; Phase 1 must determine and document minimum usable fitting samples per baseline, minimum usable calibration samples for $\alpha \in \{0.01, 0.005, 0.001\}$, and whether each $\alpha$ is statistically supportable given actual $N_{\text{cal}}$ and the chosen quantile estimator (marking unsupported $\alpha$/model combinations as unsupported and excluding them from primary claims). Calibration observations in $\mathcal{D}_{\text{train-cal}}$ are used only to compute calibration scores and determine the threshold, never to fit models, scalers, or feature transformations.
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
