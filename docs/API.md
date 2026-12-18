# ORBIT — Synthetic-Data MVP HTTP API

> **Status:** Synthetic-Data MVP (`ADR-0005`). All telemetry, detections, incidents, health assessments, and explanations are generated from deterministic synthetic models and **do not** represent empirical NASA SMAP/MSL results.

## Starting the Server

```bash
python3 -m backend.api.server
```

Default bind address: `http://127.0.0.1:8000` (Python standard-library `ThreadingHTTPServer`).

## Limitations

- **Synthetic Data Only:** `is_synthetic: true`, `nasa_smap_msl_compatible: false`.
- **In-Memory Storage:** Analysis results are stored in memory and **do not persist across server restarts**.
- **No Ground-Truth Exposure:** `ground_truth_intervals` are never used by detection/reasoning or exposed in API responses.

## Available Endpoints

### `GET /health`
Returns API availability and service metadata.

```bash
curl -s http://127.0.0.1:8000/health
```

### `GET /api/v1`
Returns API version and available endpoints.

```bash
curl -s http://127.0.0.1:8000/api/v1
```

### `GET /api/v1/spacecraft`
Returns synthetic spacecraft and channel metadata.

```bash
curl -s http://127.0.0.1:8000/api/v1/spacecraft
```

### Workspace resource endpoints

The mission-control dashboard consumes resource-oriented projections under `/api/v1/spacecraft/{spacecraft_id}`. They are backed by the same deterministic default synthetic analysis and do not expose ground-truth labels.

```bash
curl -s http://127.0.0.1:8000/api/v1/spacecraft/ORBIT-SYNTH-01/channels
curl -s http://127.0.0.1:8000/api/v1/spacecraft/ORBIT-SYNTH-01/health
curl -s http://127.0.0.1:8000/api/v1/spacecraft/ORBIT-SYNTH-01/reasoning
curl -s http://127.0.0.1:8000/api/v1/spacecraft/ORBIT-SYNTH-01/reports
```

The available resource paths are:

- `GET /api/v1/spacecraft/{spacecraft_id}`
- `GET /api/v1/spacecraft/{spacecraft_id}/channels`
- `GET /api/v1/spacecraft/{spacecraft_id}/channels/{channel_id}/telemetry`
- `GET /api/v1/spacecraft/{spacecraft_id}/incidents`
- `GET /api/v1/spacecraft/{spacecraft_id}/health`
- `GET /api/v1/spacecraft/{spacecraft_id}/reasoning`
- `GET /api/v1/spacecraft/{spacecraft_id}/reports`

### `POST /api/v1/analysis/run`
Executes the 6-stage synthetic pipeline and returns a deterministic `run_id` and structured results.

```bash
curl -s -X POST http://127.0.0.1:8000/api/v1/analysis/run \
  -H "Content-Type: application/json" \
  -d '{"spacecraft_id":"ORBIT-SYNTH-01","seed":42,"detector_method":"robust_mad"}'
```

### `GET /api/v1/analysis/{run_id}`
Retrieves a previously executed analysis result from in-memory storage.

```bash
curl -s http://127.0.0.1:8000/api/v1/analysis/RUN-000000000000
```

### `GET /api/v1/analysis/{run_id}/telemetry/{channel_id}`
Retrieves original and normalized test telemetry for a single channel in a run (never exposes `ground_truth_intervals`).

```bash
curl -s http://127.0.0.1:8000/api/v1/analysis/RUN-000000000000/telemetry/EPS-BUS-V
```

## Error Responses

Errors return structured JSON without internal tracebacks:

```json
{
  "error": {
    "code": "INVALID_PARAMETER",
    "message": "seed must be an integer."
  }
}
```

## Running API Tests

```bash
python3 -m unittest discover -s tests/api -v
```
