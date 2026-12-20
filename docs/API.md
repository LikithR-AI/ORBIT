# ORBIT — Synthetic-Data MVP HTTP API

> **Status:** Synthetic-Data MVP (`ADR-0005`). All telemetry, detections, incidents, health assessments, and explanations are generated from deterministic synthetic models and **do not** represent empirical NASA SMAP/MSL results.

## Starting the Server

```bash
python3 -m backend.api.server
```

Default bind address: `http://127.0.0.1:8000` (Python standard-library `ThreadingHTTPServer`).

## Limitations

- **Synthetic Data Only:** `is_synthetic: true`, `nasa_smap_msl_compatible: false`.
- **Storage:** Analysis runs remain in memory for the MVP. Operator accounts, sessions, and registered satellite metadata persist in SQLite at `artifacts/orbit.sqlite3` by default; set `ORBIT_DB_PATH` to override the path.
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

### `POST /api/v1/spacecraft`

Registers operator-supplied satellite metadata. This endpoint requires a bearer session, does not ingest telemetry or issue spacecraft commands, and persists profiles in SQLite.

```bash
curl -s -X POST http://127.0.0.1:8000/api/v1/spacecraft \
  -H "Content-Type: application/json" \
  -d '{"spacecraft_id":"ISRO-DEMO-01","name":"ISRO Demonstrator","operator":"ISRO","mission":"Example mission","orbit":{"altitude_km":600,"inclination_deg":97.8},"channels":[{"channel_id":"BUS-V","name":"Bus voltage","subsystem":"EPS","unit":"V"}]}'
```

Operator-supplied profiles appear in `GET /api/v1/spacecraft` with `provenance: "operator_supplied"`, `analysis_available: false`, and explicit telemetry-not-connected status. See [Satellite Registry](SATELLITE_REGISTRY.md).

### `GET /api/v1/fleet/summary`

Returns computed synthetic status and detector-interval counts for all configured spacecraft. Counts are descriptive and are not physical risk scores; cross-spacecraft causality is not inferred.

```bash
curl -s http://127.0.0.1:8000/api/v1/fleet/summary
```

### Workspace resource endpoints

The mission-control dashboard consumes resource-oriented projections under `/api/v1/spacecraft/{spacecraft_id}`. They are backed by the same deterministic default synthetic analysis and do not expose ground-truth labels.

```bash
curl -s http://127.0.0.1:8000/api/v1/spacecraft/ORBIT-SYNTH-01/channels
curl -s http://127.0.0.1:8000/api/v1/spacecraft/ORBIT-SYNTH-01/health
curl -s http://127.0.0.1:8000/api/v1/spacecraft/ORBIT-SYNTH-01/reasoning
curl -s http://127.0.0.1:8000/api/v1/spacecraft/ORBIT-SYNTH-01/reports
curl -s http://127.0.0.1:8000/api/v1/spacecraft/ORBIT-SYNTH-01/knowledge
```

The available resource paths are:

- `GET /api/v1/spacecraft/{spacecraft_id}`
- `GET /api/v1/spacecraft/{spacecraft_id}/channels`
- `GET /api/v1/spacecraft/{spacecraft_id}/channels/{channel_id}/telemetry`
- `GET /api/v1/spacecraft/{spacecraft_id}/incidents`
- `GET /api/v1/spacecraft/{spacecraft_id}/health`
- `GET /api/v1/spacecraft/{spacecraft_id}/reasoning`
- `GET /api/v1/spacecraft/{spacecraft_id}/reports`
- `GET /api/v1/spacecraft/{spacecraft_id}/knowledge` — configured structured facts and their source references; this is not arbitrary document ingestion.

### `POST /api/v1/assistant/query`

Retrieves configured spacecraft, fleet, telemetry, analysis, or structured knowledge before returning an evidence-separated response. Supply a spacecraft ID in `spacecraft_id` or the query for spacecraft-scoped questions; otherwise the assistant requests context rather than silently selecting a spacecraft. Fleet questions do not require a spacecraft ID.

```bash
curl -s -X POST http://127.0.0.1:8000/api/v1/assistant/query \
  -H "Content-Type: application/json" \
  -d '{"query":"Show evidence for EPS-BUS-V","spacecraft_id":"ORBIT-SYNTH-01"}'
```

The response separates observed facts, retrieved source-backed facts, model outputs, hypotheses, unknowns, recommendations, references, and retrieval tool calls. The current provider is deterministic and rule-based; no external LLM provider or command execution is configured. All responses are marked synthetic.

Explicit channel identifiers are resolved against configured spacecraft metadata. An unknown explicit channel is reported as unavailable and does not trigger telemetry retrieval for a different channel. Missing structured profile facts (such as an unconfigured launch date) are described as unavailable, not as evidence that the fact is false. Ambiguous requests receive a clarification instead of an unrelated default analysis.

### `POST /api/v1/analysis/run`

Executes the 6-stage synthetic pipeline and returns a deterministic `run_id` and structured results.

```bash
curl -s -X POST http://127.0.0.1:8000/api/v1/analysis/run \
  -H "Content-Type: application/json" \
  -d '{"spacecraft_id":"ORBIT-SYNTH-01","seed":42,"detector_method":"robust_mad"}'
```

### `POST /api/v1/ml/experiment/run`

Runs the full deterministic synthetic ML comparison, including the baseline suite and the temporal autoencoder. The response includes algorithm names, precision/recall/F1 percentages, event coverage, false-alarm rate, causal delay, provenance, and limitations. It does not expose synthetic ground-truth intervals.

```bash
curl -s -X POST http://127.0.0.1:8000/api/v1/ml/experiment/run \
  -H "Content-Type: application/json" \
  -d '{"seed":42}'
```

### `GET /api/v1/ml/experiment/{experiment_id}`

Retrieves a completed ML experiment from in-memory storage.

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

## Frontend same-origin proxy

The Next.js frontend proxies only `POST /api/orbit/assistant/query` and `POST /api/orbit/analysis/run`. It accepts JSON request bodies up to 8,192 bytes and enforces that limit while reading the request stream, including when `Content-Length` is absent or understates the body. A malformed or unsafe `Content-Length` returns HTTP `400` (`invalid_content_length`); a declared or actual body over the limit returns HTTP `413` (`body_too_large`). Exactly 8,192 bytes and empty bodies pass the size check. The proxy does not buffer an unbounded body before enforcing the limit.

Run the dependency-free frontend body-limit tests from the repository root with `pnpm --dir frontend test`.
