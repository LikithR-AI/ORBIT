"""Standard-library HTTP server entrypoint for ORBIT Synthetic-Data MVP API."""

from __future__ import annotations

from http.server import ThreadingHTTPServer

from backend.api.routes import make_handler
from backend.api.service import OrbitApiService


def create_server(
    host: str = "127.0.0.1",
    port: int = 8000,
    service: OrbitApiService | None = None,
) -> ThreadingHTTPServer:
    """Create a ThreadingHTTPServer bound to the ORBIT API handler."""
    svc = service or OrbitApiService()
    handler_cls = make_handler(svc)
    return ThreadingHTTPServer((host, port), handler_cls)


def run_server(host: str = "127.0.0.1", port: int = 8000) -> None:
    """Start the ORBIT HTTP API server and block until interrupted."""
    server = create_server(host=host, port=port)
    try:
        server.serve_forever()
    finally:
        server.server_close()


if __name__ == "__main__":
    run_server()
