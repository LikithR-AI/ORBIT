# ORBIT Satellite Registry

ORBIT now has a small backend library for operator-supplied satellite profiles:

```text
Satellite profile form
        ↓
POST /api/v1/spacecraft
        ↓
backend/satellites/ registry
        ↓
GET /api/v1/spacecraft
        ↓
Fleet globe + spacecraft workspace
```

## Add a satellite in the dashboard

1. Start the backend:

   ```bash
   cd /home/likes/Projects/ORBIT
   python3 -m backend.api.server
   ```

2. Start the frontend in another terminal:

   ```bash
   cd /home/likes/Projects/ORBIT/frontend
   pnpm dev
   ```

3. Open `http://127.0.0.1:3000/satellites`.
4. If prompted, use the ORBIT development login screen first.
5. Use **Add satellite profile** on the Satellite Registry page. A compact **+ Satellite** button is also available in the top bar, and the three-dot workspace menu contains all workspace pages.
6. Select one of the clearly labelled demonstration examples if you want a safe test profile, or enter approved operator metadata.
7. Enter the spacecraft ID, name, operator, mission, optional orbit values, and optional comma-separated channel IDs.
8. Click **Register satellite**. The satellite appears in the fleet list and globe immediately.

The dashboard labels the entry as **Operator supplied**. If orbit values are omitted, the globe uses an illustrative position for spatial context and does not claim that it is the real orbit.

## Add through the API

Create an operator session first, then send the returned token with registration requests:

```bash
curl -s -X POST http://127.0.0.1:8000/api/v1/auth/register \
  -H "Content-Type: application/json" \
  -d '{"username":"operator.demo","password":"SecurePass123"}'
```

Use the `token` value from that response as `<token>` below.

```bash
curl -s -X POST http://127.0.0.1:8000/api/v1/spacecraft \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer <token>" \
  -d '{
    "spacecraft_id": "ISRO-DEMO-01",
    "name": "ISRO Demonstrator",
    "operator": "ISRO",
    "mission": "Operator supplied mission",
    "spacecraft_type": "Earth observation",
    "description": "Metadata supplied by the operator",
    "orbit": {
      "altitude_km": 600,
      "inclination_deg": 97.8
    },
    "channels": [
      {
        "channel_id": "BUS-V",
        "name": "Bus voltage",
        "subsystem": "EPS",
        "unit": "V",
        "sampling_interval_s": 1
      }
    ]
  }'
```

Verify the registered profile:

```bash
curl -s -H "Authorization: Bearer <token>" http://127.0.0.1:8000/api/v1/spacecraft
curl -s -H "Authorization: Bearer <token>" http://127.0.0.1:8000/api/v1/spacecraft/ISRO-DEMO-01
curl -s -H "Authorization: Bearer <token>" http://127.0.0.1:8000/api/v1/spacecraft/ISRO-DEMO-01/channels
```

## Important boundary

Registration stores metadata only. It does not upload telemetry, connect to a spacecraft, issue commands, or run anomaly detection. The profile workspace reports `UNKNOWN` health and `telemetry not connected` until an approved ingestion adapter is added.

The HTTP server persists registered profiles in SQLite at `artifacts/orbit.sqlite3` by default. Set `ORBIT_DB_PATH` to choose another path. The library boundary is `backend/satellites/`; a future PostgreSQL implementation can replace the storage behind `SatelliteRegistry` after a storage decision is approved.

## Login boundary

The frontend now has `/login` with backend registration and login. Passwords are stored as salted PBKDF2-SHA256 hashes, and the API stores only hashed short-lived bearer sessions. The browser keeps the token in session storage for this local MVP. Use HTTPS, an approved identity provider, secret management, rate limiting, audit logging, and a production database before operational use.
