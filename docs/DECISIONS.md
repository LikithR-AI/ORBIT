# ORBIT — Architecture Decision Records

## Approved Decisions

None. No technical, architectural, dataset, or product decisions have been formally approved by the project owner yet.

## Pending Decisions

All items below remain **pending project-owner approval**. Proposed options are documented for review only and are not final decisions.

### A. Research
- **Initial Research Questions:** Approval of `RQ-1` through `RQ-5` proposed in `docs/RESEARCH_PLAN.md` (covering anomaly detection, temporal/contextual analysis, incident grouping, false-positive reduction, and explainability).
- **Research Contribution & Novelty:** Confirmation of target research scope (baseline benchmarking vs. novel method development, pending literature review).
- **Evaluation Methodology:** Approval of the baseline-first methodology, chronological split protocol, and event-level/point-level evaluation metrics (Precision, Recall, F1, FPR, Detection Delay, PR-AUC).

### B. Dataset
- **Initial NASA Mission & Dataset:** Selection of the initial validated NASA telemetry dataset (e.g., evaluating candidates such as NASA SMAP or NASA MSL; neither is selected yet).
- **Dataset Version & Selection Criteria:** Approval of the five-part selection criteria (channel structure, anomaly labels, size/accessibility, documentation/provenance, reproducibility) in `docs/DATA_STRATEGY.md`.
- **Data Access & Licensing Considerations:** Verification of authoritative NASA repository access, redistribution/research licensing, and checksum manifest requirements.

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

No historical decisions have been recorded yet. All future approved or rejected decisions will be logged here using the following ADR format:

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
