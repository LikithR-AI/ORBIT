"""Standard-library HTTP server entrypoint for ORBIT Synthetic-Data MVP API."""

from __future__ import annotations

from http.server import ThreadingHTTPServer
import os

from backend.api.routes import make_handler
from backend.api.service import OrbitApiService


def create_server(
    host: str = "127.0.0.1",
    port: int = 8000,
    service: OrbitApiService | None = None,
) -> ThreadingHTTPServer:
    """Create a ThreadingHTTPServer bound to the ORBIT API handler."""
    database_url = os.environ.get("DATABASE_URL") or os.environ.get("ORBIT_DB_PATH", "artifacts/orbit.sqlite3")
    svc = service or OrbitApiService(database_url)
    handler_cls = make_handler(svc)
    return ThreadingHTTPServer((host, port), handler_cls)


def run_server(host: str = "127.0.0.1", port: int = 8000) -> None:
    """Start the ORBIT HTTP API server and block until interrupted."""
    resolved_host = os.environ.get("HOST", host)
    resolved_port = int(os.environ.get("PORT", str(port)))
    server = create_server(host=resolved_host, port=resolved_port)
    try:
        server.serve_forever()
    finally:
        server.server_close()


if __name__ == "__main__":
    run_server()
