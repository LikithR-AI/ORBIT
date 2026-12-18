# ORBIT — Spacecraft Intelligence Dashboard (`frontend/`)

> **Status:** Synthetic-Data MVP (`ADR-0005`). Next.js/React dashboard with a dark mission-control interface, optional illustrative 3D Earth environment, and API-backed telemetry workspaces. All telemetry, health, incident, and reasoning outputs originate from the ORBIT backend API and represent synthetic models only.

## Startup Instructions

1. Start the ORBIT backend API (`http://127.0.0.1:8000`):
   ```bash
   python3 -m backend.api.server
   ```
2. Start the Next.js frontend (`http://127.0.0.1:3000`):
   ```bash
   cd frontend
   pnpm install --frozen-lockfile
   pnpm dev
   ```
3. Open `http://127.0.0.1:3000` in your browser.

The frontend proxy defaults to `http://127.0.0.1:8000/api/v1`. Set `ORBIT_API_URL` when the backend is hosted elsewhere.

## Architecture & Files

- `frontend/app/(mission)/` — Mission overview, fleet, spacecraft, telemetry, incident, health, reasoning, and reports routes.
- `frontend/components/` — Persistent mission shell, accessible data states, telemetry charts, incident explorer, and illustrative Earth/fleet environment.
- `frontend/lib/api/` — Typed API client, parsers, endpoint definitions, and contract error handling.
- `frontend/app/api/orbit/` — Same-origin read-only proxy to the Python ORBIT API.
- `frontend/index.html`, `frontend/app.js`, and `frontend/styles.css` — Preserved static dashboard fallback from the earlier MVP milestone.

## API Extensions Added for M9

- `GET /api/v1/analysis/{run_id}/telemetry/{channel_id}` — Returns `original_telemetry`, `normalized_telemetry`, `sample_indices`, `unit`, `sampling_interval_s`, and `provenance` (never `ground_truth_intervals`).
- Configurable CORS for the legacy static dashboard (`http://localhost:5500`, `http://127.0.0.1:5500`) and Next.js development server (`http://localhost:3000`, `http://127.0.0.1:3000`).
