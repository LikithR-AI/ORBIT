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
