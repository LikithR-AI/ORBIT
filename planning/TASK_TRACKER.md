# ORBIT — Task Tracker

## Current Phase

Phase 0: Project Planning, Candidate Evaluation & Approvals.

## Completed

- Repository initialization.
- Git initialization.
- Basic project configuration.
- Agent instructions (`AGENTS.md`).
- Initial documentation structure.
- Planning documents drafted and updated with frozen methodology (`DEC-M1`–`DEC-M7`, pending formal project-owner approval):
  - `docs/PROJECT_OVERVIEW.md` (drafted, not approved)
  - `docs/REQUIREMENTS.md` (drafted, not approved)
  - `docs/ARCHITECTURE.md` (drafted, not approved)
  - `docs/DATA_STRATEGY.md` (drafted, not approved)
  - `docs/RESEARCH_PLAN.md` (drafted, not approved)
  - `docs/DECISIONS.md` (drafted, no decisions approved)
  - `planning/IMPLEMENTATION_PLAN.md` (drafted, not approved)

## In Progress

- Final documentation review and project-owner approval preparation.

## Pending

- Candidate NASA dataset evaluation.
- Project-owner decisions on dataset selection and licensing.
- Architecture and technology-stack approval.
- Research and product scope approval.
- Dataset acquisition and validation (Phase 1), including mandatory `DEC-M1`–`DEC-M7` verification audit (checksums, `[-1, 1]` scaling bounds, `P-2` duplicates, `num_values == len(test)`, `{0, 1}` commands, `train` length for 80/20 + purge gap, and $\mathcal{G}_{\text{orig}} \mapsto \mathcal{G}$ coalescing).
- Subsequent research and implementation phases (Phases 2–5).

## Blockers

- Implementation is blocked pending required project-owner approvals (Dataset Selection & Licensing, Architecture & Technology Stack, and Research & Product Scope) recorded in `docs/DECISIONS.md`.
