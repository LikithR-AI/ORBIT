
# ORBIT — Agent Instructions

## Project Identity
Name: ORBIT
Domain: Aerospace AI and Spacecraft Intelligence
Status: Synthetic-Data MVP phase (authorized per `ADR-0005`; real NASA dataset acquisition and empirical validation deferred).

## Primary Objective
Develop a modular, research-oriented platform for spacecraft telemetry analysis, anomaly detection, incident investigation, and evidence-based engineering decision support.

## Mandatory Rules

1. Follow approved documentation and technical decisions.
2. Never invent datasets, scientific results, or requirements.
3. Do not modify approved architecture without permission.
4. Do not implement features outside the assigned task.
5. Never begin implementation without explicit approval.
6. Preserve existing working code.
7. Avoid unnecessary dependencies and abstractions.
8. Maintain modular, maintainable code.
9. Validate changes with relevant tests.
10. Document significant technical decisions.

## Token Efficiency

1. Inspect only files relevant to the current task.
2. Never read the entire repository unnecessarily.
3. Do not repeat information already documented.
4. Keep responses concise and technical.
5. Avoid unnecessary code generation.
6. Avoid unrelated refactoring.
7. Do not dump entire datasets or logs.
8. Prefer targeted file searches and summaries.
9. Use existing documentation as the source of truth.
10. Do not recreate existing files or functionality.

## Development Workflow

1. Understand the assigned task.
2. Inspect relevant documentation and files.
3. Identify dependencies and assumptions.
4. Present a plan for approval when required.
5. Implement only the approved task.
6. Run relevant validation.
7. Report modified files, tests, and remaining issues.

## Scientific Integrity

- Every anomaly must have supporting evidence.
- Distinguish abnormal behaviour from confirmed failures.
- Report uncertainty and limitations.
- Preserve dataset provenance.
- Ensure experiments are reproducible.
- Never present AI-generated hypotheses as verified facts.

## Reporting Format

After each task, report:

- Completed work
- Modified files
- Validation performed
- Known limitations
- Next recommended task

Keep reports concise.

## Current Permissions & Restrictions (`ADR-0005`)

ORBIT has transitioned from planning-only to the **Synthetic-Data MVP** phase.

- **Permitted (after governance verification):** Implementing Synthetic-Data MVP application code, backend services, frontend components, synthetic telemetry generators, and baseline/evaluation interfaces aligned with `DEC-M1`–`DEC-M7` and `docs/ARCHITECTURE.md`.
- **Prohibited / Deferred:** Downloading or extracting real NASA SMAP/MSL datasets (`ADR-0002`), running Phase 1B empirical array validation (`ADR-0004`), redistributing third-party datasets (`ADR-0003`), or presenting synthetic-data outputs as empirical NASA benchmark results.
