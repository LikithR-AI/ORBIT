# ORBIT — Architecture Decision Records

## Approved Decisions

No architecture, technology-stack, product-scope, or dataset-acquisition decisions have been approved yet. The project owner has reviewed and accepted the **Phase 1A audit** subject to qualifications, and issued **Decisions A, B, and C** below.

### Phase 1A Audit Findings (Reviewed and Accepted with Qualifications)

1. **`P-2` Duplicate Conflicting Annotations:** `P-2` appears twice in `labeled_anomalies.csv` with conflicting, overlapping intervals.
   - Exclude `P-2` from primary channel-level aggregates.
   - Include a clearly separated sensitivity analysis using the coalesced union of its two intervals.
   - Preserve the original annotation records and provenance.
2. **Evaluated Sample Count Reconciliation (`496,444` vs. `488,495`):**
   - The published `496,444` evaluated values include `P-2` twice.
   - The unique-channel evaluated count from the audited results CSV is `488,495`.
   - Do not silently substitute one count for the other; clearly distinguish published benchmark statistics from ORBIT's unique-channel statistics.
3. **Upstream Preprocessing and Evaluation Limitations:**
   - The upstream README documents test-set min/max scaling, while actual array scaling bounds remain **unverified**.
   - Original Telemanom source code does not normalize loaded arrays.
   - Training-window shuffling creates potential validation leakage.
   - Test-window threshold optimization introduces noncausal evaluation behaviour.
   - Explicitly distinguish verified upstream code behaviour from actual array properties.
4. **Short-Channel Feasibility (`D-12`, `T-9`):**
   - `D-12` and `T-9` have particularly short implied training lengths.
   - Phase 1B empirical evaluation (when separately authorized) must evaluate fitting and calibration feasibility separately for each selected baseline and $\alpha$; unsupported combinations must not enter primary claims.
5. **Cross-Channel Limitations:**
   - The SMAP/MSL distributed benchmark cannot presently support verified synchronized cross-channel analysis or physical root-cause attribution.
   - Preserve these as dataset-specific limitations, not universal limitations of spacecraft telemetry research.

### Project-Owner Decisions (Phase 1A / Phase 1B Boundary)

- **DECISION A — Dataset acquisition:** **NOT AUTHORIZED.**
  - Do not download the Kaggle mirror or original archive.
  - Before any acquisition authorization, investigate:
    - Kaggle dataset owner and provenance.
    - Dataset terms and redistribution permissions.
    - Whether NASA/JPL data usage conditions can be established.
    - Whether the Kaggle mirror provides meaningful integrity evidence.
  - Dataset acquisition requires:
    - Completion of Decision A's pre-acquisition provenance, terms, NASA/JPL usage, and mirror-integrity investigations.
    - Resolution of Decision B's repository-versus-dataset licensing issue.
    - Explicit project-owner authorization.
  - A locally calculated SHA-256 checksum is required after any future authorized acquisition, but must not be represented as proof of upstream authenticity.
- **DECISION B — Licensing:** **UNRESOLVED.**
  - Record the discrepancy between the upstream README (`Apache 2.0`) and `LICENSE.txt` (`Caltech/JPL BSD-style`).
  - Do not select one license by assumption.
  - Distinguish repository source-code licensing from dataset licensing.
  - Do not redistribute dataset files without established permission.
- **DECISION C — Phase 1B:** **AUTHORIZED FOR PREPARATION ONLY.**
  - **Phase 1B preparation (AUTHORIZED):**
    - Design the local array-validation checklist.
    - Define integrity checks.
    - Prepare empirical sample-feasibility calculations.
    - Define expected validation outputs and reproducibility records.
  - **Phase 1B empirical execution and implementation (NOT AUTHORIZED):**
    - Downloading or extracting datasets.
    - Running empirical array validation.
    - Installing dependencies.
    - Writing application code or ML models.

## Pending Decisions

All items below remain **pending project-owner approval**. Proposed options are documented for review only and are not final decisions.

### A. Research
- **Initial Research Questions:** Approval of `RQ-1` through `RQ-5` proposed in `docs/RESEARCH_PLAN.md` (covering anomaly detection, temporal/contextual analysis, incident grouping, false-positive reduction, and explainability).
- **Research Contribution & Novelty:** Confirmation of target research scope (baseline benchmarking vs. novel method development, pending literature review).
- **Evaluation Methodology:** Approval of the baseline-first methodology, chronological split protocol, and event-level/point-level evaluation metrics (Precision, Recall, F1, FPR, Detection Delay, PR-AUC).

### B. Dataset
- **Initial NASA Mission & Dataset:** Selection of the initial validated NASA telemetry dataset (e.g., evaluating candidates such as NASA SMAP or NASA MSL; neither is approved for acquisition yet — see **Decision A: NOT AUTHORIZED**).
- **Dataset Version & Selection Criteria:** Approval of the five-part selection criteria (channel structure, anomaly labels, size/accessibility, documentation/provenance, reproducibility) in `docs/DATA_STRATEGY.md`.
- **Data Access & Licensing Considerations:** Resolution of **Decision A** pre-acquisition provenance/integrity checks and **Decision B (UNRESOLVED)** licensing discrepancy (upstream README `Apache 2.0` vs. `LICENSE.txt` `Caltech/JPL BSD-style`; source-code vs. dataset licensing; redistribution restrictions).

### C. Architecture
- **Modular Monolith vs. Alternative Architecture:** Approval of the proposed modular monolith backend with decoupled frontend (vs. microservices or pure notebook/script-based prototype).
- **Backend & Frontend Technology Selection:** Approval of proposed stack (Python, FastAPI, Next.js, TypeScript, and visualization library selection).
- **Database & Storage Strategy:** Approval of Apache Parquet for processed telemetry and PostgreSQL for metadata/results.
- **API & Communication Strategy:** Approval of RESTful HTTP API design, authentication mechanism, and read-only analytical endpoint boundaries.

### D. Product
- **Initial Release Scope:** Confirmation of confirmed vs. proposed functional requirements (`FR-1` to `FR-8` in `docs/REQUIREMENTS.md`), including whether subsystem health assessment and incident grouping are in the first prototype milestone.
- **User Roles:** Approval of target user roles (operations engineers, subsystem engineers, researchers) and role-based access boundaries.
- **Dashboard & Analysis Capabilities:** Approval of time-series visualization, anomaly overlay, and evidence-report UI requirements.

### E. Development
- **Testing Strategy:** Approval of unit, integration, reproducibility, and data-validation testing requirements.
- **Deployment Strategy:** Approval of containerized local development (e.g., Docker Compose) and future research-server deployment boundaries.
- **Development Milestones:** Approval of phased milestones transitioning from planning to dataset validation, baseline implementation, and prototype evaluation.

### F. Methodology Decisions (`DEC-M1` to `DEC-M7` — Approved in Principle as Methodology Recommendations; Dataset-Dependent Conclusions Pending Phase 1 Verification & Final Sign-Off)

| Decision ID | Topic | Recommended Option & Rationale | Mandatory Phase 1 Verification Conditions |
| :--- | :--- | :--- | :--- |
| **DEC-M1** | **Cross-Channel `RQ-3` / `FR-7` Scope on SMAP/MSL** | **Option A (Recommended):** Scope `RQ-3` on SMAP/MSL to *within-channel temporal grouping* + *command-conditioned detection* (`Ridge-ARX`), and defer *cross-channel* correlation (`FR-7`) until a time-synchronized multivariate dataset is validated. Matches SMAP/MSL's independent channel files while preserving `FR-7` for future synchronized datasets. | Verify varying per-channel `num_values` and absence of shared clock metadata. |
| **DEC-M2** | **SMAP Channel `P-2` & Ground-Truth Interval Coalescing** | **Option A (Recommended):** Exclude `P-2` from primary benchmark aggregates (if Phase 1 audit confirms conflicting duplicate rows) and report a coalesced-interval sensitivity check; preserve both original annotations ($\mathcal{G}_{\text{orig}}, M_{\text{orig}}$) and deterministically coalesced disjoint evaluation intervals ($\mathcal{G}, M$). | Audit `labeled_anomalies.csv` for duplicate rows, overlaps, and bounds. |
| **DEC-M3** | **Threshold Calibration Rule** | **Option A (Recommended):** Empirical tail quantile $\tau_{\text{quant}}(\alpha) = Q_{1-\alpha}(S_{\text{cal}})$ on held-out training calibration slice $\mathcal{D}_{\text{train-cal}}$ as **primary**; Robust MAD-Z as **secondary** comparison; Causal Rolling MAD as **ablation**; complemented by threshold-free $\operatorname{VUS-PR}$ (diagnostic only). | Verify sufficient `train` length per channel: $N_{\text{eff}} = N_{\text{tr}} - N_{\text{purge}} \ge 2$ (a mathematical non-empty-split condition only, not evidence of adequate fitting or calibration). Phase 1 must determine and document: (a) minimum usable fitting samples per selected baseline, (b) minimum usable calibration samples for empirical quantiles at $\alpha \in \{0.01, 0.005, 0.001\}$, and (c) whether each $\alpha$ is statistically supportable given actual $N_{\text{cal}}$ and the chosen quantile estimator; unsupported $\alpha$/model combinations must be marked unsupported and excluded from primary claims. |
| **DEC-M4** | **Causal vs. Offline Grouping Scope** | **Option A (Recommended):** Evaluate raw alarms ($k_{\text{on}}=1, g_{\max}=0$), **Causal** grouping (Mode A, strictly $\le t$), and **Offline** grouping (Mode B, retrospective) in separated result tables. Prevents offline smoothing from masquerading as causal detection latency. | Confirm discrete index ordering per channel. |
| **DEC-M5** | **Event-Matching Overlap Criterion & Algorithm** | **Option A (Recommended):** Primary criterion $\operatorname{IoU}(G_i, E_j) \ge 0.1$ via Three-Stage Exact Integer Protocol (Max-Cardinality $\to$ Max-Intersection Min-Cost Max-Flow $\to$ Deterministic Lexicographic Tie-Breaking with node-skipping and combined locked+residual feasibility), paired with $\operatorname{IoU} \ge 0.3$ and $\ge 0.5$ sensitivity analyses, plus separate Event Coverage ($|G_i \cap E_j| \ge 1$) and localization-quality reporting. Point Adjustment (PA) is banned. | Validate coalesced disjoint ground-truth intervals before matching. |
| **DEC-M6** | **Command-Input Policy** | **Option A (Recommended):** Run paired ablations for predictors: *(i) Telemetry-only (`col 0`)* vs. *(ii) Command-conditioned detection with strictly lagged commands (`lag >= 1`)*; forbid command reconstruction error in anomaly scores. | Verify `{0, 1}` integrity of command columns `1..D-1`. |
| **DEC-M7** | **Baseline Suite Composition** | **Option A (Recommended):** Re-anchor Phase 2 baselines around independent models (`B0a`/`B0b` sanity, `B1`–`B3` distribution/step, `B4` `Ridge-AR`, `B5` `Ridge-ARX`, `B6` `IF-Window` causal embedding), with multi-seed reporting (`R = 30` for `B0a`, `R = 10` for `B6`). | Verify `[-1, 1]` scaling bounds, `NaN`/`Inf`, and `num_values == len(test)`. |

## Decision History

Historical and current project-owner decisions are logged below using the standard ADR format:

```markdown
### ADR-XXXX: <Title>
- **Status:** Proposed | Approved | Superseded | Rejected
- **Context:** <Problem statement, constraints, and relevant background>
- **Options Considered:**
  1. <Option A — pros/cons>
  2. <Option B — pros/cons>
- **Decision:** <Chosen option and rationale>
- **Consequences:** <Expected impact, trade-offs, and follow-up actions>
```

### ADR-0001: Acceptance of Phase 1A Audit Findings with Qualifications
- **Status:** Approved (with qualifications)
- **Context:** Phase 1A audited upstream metadata, `labeled_anomalies.csv`, the audited results CSV, and original Telemanom code prior to any dataset download. The audit identified duplicate/conflicting `P-2` intervals, evaluated count discrepancies (`496,444` published vs. `488,495` unique-channel), upstream preprocessing/evaluation limitations, short implied training lengths for `D-12` and `T-9`, and cross-channel limitations on SMAP/MSL.
- **Options Considered:**
  1. Accept Phase 1A findings unqualified without separating `P-2`, count definitions, code vs. array verification, or short-channel feasibility.
  2. Accept Phase 1A findings subject to explicit methodological and reporting qualifications.
- **Decision:** Option 2 — Accept Phase 1A findings subject to all five qualifications: exclude `P-2` from primary channel-level aggregates while keeping a separated coalesced-union sensitivity analysis and original provenance; distinguish published `496,444` from unique-channel `488,495` counts without silent substitution; distinguish verified Telemanom code behaviour (no array normalization, training-window shuffle leakage, noncausal test-window threshold optimization) from unverified array scaling bounds; evaluate `D-12`/`T-9` and per-baseline/$\alpha$ feasibility in Phase 1B (excluding unsupported combinations from primary claims); and record SMAP/MSL cross-channel/root-cause limitations as dataset limitations rather than universal spacecraft telemetry research limitations.
- **Consequences:** Preserves scientific integrity across planning and downstream evaluation specs (`DEC-M1`–`DEC-M7` mathematical methodology remains unchanged); requires explicit dual reporting and Phase 1B preparation checks.

### ADR-0002: Decision A — Dataset Acquisition Authorization
- **Status:** Approved (`NOT AUTHORIZED`)
- **Context:** Acquiring SMAP/MSL archives or third-party Kaggle mirrors without verified provenance, redistribution terms, and integrity evidence risks violating governance and reproducibility requirements.
- **Options Considered:**
  1. Authorize immediate download of the Kaggle mirror or original archive for local inspection.
  2. Withhold acquisition authorization pending pre-acquisition provenance, terms, NASA/JPL usage, and mirror-integrity investigations.
- **Decision:** Option 2 — **Dataset acquisition is NOT AUTHORIZED.** Do not download the Kaggle mirror or original archive. Before acquisition can be considered, investigate: (a) Kaggle dataset owner and provenance, (b) dataset terms and redistribution permissions, (c) whether NASA/JPL data usage conditions can be established, and (d) whether the Kaggle mirror provides meaningful integrity evidence. Dataset acquisition requires: (1) completion of Decision A's pre-acquisition provenance, terms, NASA/JPL usage, and mirror-integrity investigation, (2) resolution of Decision B's repository-versus-dataset licensing issue, and (3) explicit project-owner authorization. A locally calculated SHA-256 checksum is required after any future authorized acquisition, but must not be represented as proof of upstream authenticity.
- **Consequences:** Phase 1B empirical execution (dataset download, extraction, and array validation) remains blocked until Decision A's pre-acquisition investigation is completed, Decision B's repository-versus-dataset licensing issue is resolved, and explicit project-owner authorization is granted.

### ADR-0003: Decision B — Repository Source-Code vs. Dataset Licensing
- **Status:** Unresolved (Project-owner decision recorded)
- **Context:** Upstream documentation exhibits a licensing discrepancy between the README (`Apache 2.0`) and `LICENSE.txt` (`Caltech/JPL BSD-style`), and dataset redistribution terms remain unestablished.
- **Options Considered:**
  1. Assume one license (`Apache 2.0` or `Caltech/JPL BSD-style`) applies to both source code and dataset files.
  2. Record the discrepancy as unresolved, separate source-code licensing from dataset licensing, and prohibit dataset redistribution without established permission.
- **Decision:** Option 2 — **Licensing remains UNRESOLVED.** Record the README `Apache 2.0` versus `LICENSE.txt` `Caltech/JPL BSD-style` discrepancy, do not select a license by assumption, distinguish repository source-code licensing from dataset licensing, and prohibit redistribution of dataset files without established permission.
- **Consequences:** Blocks dataset acquisition and any downstream redistribution until legal/licensing provenance is resolved and approved.

### ADR-0004: Decision C — Phase 1B Preparation-Only Authorization
- **Status:** Approved (`AUTHORIZED FOR PREPARATION ONLY`; empirical execution `NOT AUTHORIZED`)
- **Context:** While dataset acquisition (`Decision A`) and licensing (`Decision B`) remain blocked, planning and validation design work for Phase 1B can proceed safely without downloading data or writing implementation code.
- **Options Considered:**
  1. Block all Phase 1B work until acquisition is authorized.
  2. Authorize Phase 1B preparation deliverables only while explicitly prohibiting empirical execution and implementation.
- **Decision:** Option 2 — **Phase 1B is AUTHORIZED FOR PREPARATION ONLY.** Permitted activities are strictly limited to designing the local array-validation checklist, defining integrity checks, preparing empirical sample-feasibility calculations (including `D-12` and `T-9` across baselines and $\alpha$), and defining expected validation outputs and reproducibility records. Downloading or extracting datasets, running empirical array validation, installing dependencies, and writing application code or ML models are **NOT AUTHORIZED**.
- **Consequences:** Enables rigorous Phase 1B validation readiness without violating planning-phase code restrictions or acquisition/licensing blocks.

### ADR-0005: Transition to Synthetic-Data MVP Implementation
- **Status:** Approved (`AUTHORIZED FOR SYNTHETIC-DATA MVP`)
- **Context:** Real NASA SMAP/MSL dataset acquisition (`ADR-0002` / Decision A) and licensing (`ADR-0003` / Decision B) remain blocked/deferred, and Phase 1B empirical execution (`ADR-0004` / Decision C) remains unauthorized. To enable engineering progress without violating dataset governance or scientific integrity, the project owner has authorized transitioning ORBIT from planning-only to a **Synthetic-Data MVP** phase.
- **Options Considered:**
  1. Remain in planning-only mode until real NASA dataset acquisition and licensing are resolved.
  2. Authorize Synthetic-Data MVP implementation using deterministic, explicitly labeled synthetic spacecraft telemetry, while deferring real NASA dataset acquisition and empirical research validation.
- **Decision:** Option 2 — **ORBIT is authorized for Synthetic-Data MVP implementation** after governance verification. Real NASA dataset acquisition (`ADR-0002`), licensing resolution (`ADR-0003`), and Phase 1B empirical execution (`ADR-0004`) are **deferred** and remain **NOT AUTHORIZED**. `DEC-M1` through `DEC-M7` remain preserved as the frozen methodology for empirical/scientific evaluation and are not invalidated; Synthetic-Data MVP components must respect `DEC-M1`–`DEC-M7` interfaces (e.g., discrete index semantics, causal vs. offline separation, banned PA) without claiming empirical NASA benchmark results.
- **Consequences:** Permits modular backend, frontend, synthetic data generator, and baseline/MVP pipeline implementation after governance verification, while strictly prohibiting real NASA dataset downloads, empirical NASA claims, or unverified scientific results.
