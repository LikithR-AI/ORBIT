# ORBIT

Operational Reasoning and Behaviour Intelligence for Spacecraft Telemetry.

## Project Overview

ORBIT is a research-oriented aerospace intelligence platform designed to analyse spacecraft telemetry, detect anomalies, investigate incidents, and support evidence-based engineering decisions.

## Development Status

Synthetic-Data MVP implementation. The Python backend and Next.js mission-control dashboard are runnable locally; all telemetry and analysis results are explicitly synthetic.

## Documentation

### Project Documentation
- [Project Overview](docs/PROJECT_OVERVIEW.md)
- [Requirements](docs/REQUIREMENTS.md)
- [Architecture](docs/ARCHITECTURE.md)
- [Data Strategy](docs/DATA_STRATEGY.md)
- [Research Plan](docs/RESEARCH_PLAN.md)
- [Decisions](docs/DECISIONS.md)

### Planning and Tracking
- [Implementation Plan](planning/IMPLEMENTATION_PLAN.md)
- [Task Tracker](planning/TASK_TRACKER.md)

## Development Principles

- Evidence-based analysis.
- Scientific reproducibility.
- Modular architecture.
- Explainable anomaly detection.
- Human-supervised decision support.

## Run locally

Start the backend with `python3 -m backend.api.server`, then start the dashboard with `cd frontend && pnpm dev`. Open `http://127.0.0.1:3000`.

See [Dashboard](docs/DASHBOARD.md) and [API](docs/API.md) for the complete startup and endpoint instructions.
