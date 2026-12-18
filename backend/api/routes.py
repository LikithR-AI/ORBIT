"""HTTP route dispatching for the ORBIT Synthetic-Data MVP API."""

from __future__ import annotations

import json
from http.server import BaseHTTPRequestHandler
from typing import Any
from urllib.parse import urlparse

from backend.api.models import ApiError
from backend.api.schemas import parse_analysis_request
from backend.api.service import OrbitApiService


DEFAULT_ALLOWED_ORIGINS: tuple[str, ...] = (
    "http://localhost:5500",
    "http://127.0.0.1:5500",
    "http://localhost:3000",
    "http://127.0.0.1:3000",
)


def make_handler(
    service: OrbitApiService,
    allowed_origins: tuple[str, ...] = DEFAULT_ALLOWED_ORIGINS,
) -> type[BaseHTTPRequestHandler]:
    """Create a BaseHTTPRequestHandler bound to an OrbitApiService instance."""

    class OrbitRequestHandler(BaseHTTPRequestHandler):
        def log_message(self, format: str, *args: Any) -> None:
            return  # Suppress default stderr logging during tests

        def _send_cors_headers(self) -> None:
            origin = self.headers.get("Origin")
            if origin and origin in allowed_origins:
                self.send_header("Access-Control-Allow-Origin", origin)
                self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
                self.send_header("Access-Control-Allow-Headers", "Content-Type")
                self.send_header("Vary", "Origin")

        def _send_json(self, status_code: int, payload: dict[str, Any]) -> None:
            body = json.dumps(payload).encode("utf-8")
            self.send_response(status_code)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self._send_cors_headers()
            self.end_headers()
            self.wfile.write(body)

        def do_OPTIONS(self) -> None:
            self.send_response(204)
            self._send_cors_headers()
            self.end_headers()

        def _send_error_json(self, status_code: int, error_code: str, message: str) -> None:
            self._send_json(
                status_code,
                {"error": {"code": error_code, "message": message}},
            )

        def do_GET(self) -> None:
            path = urlparse(self.path).path
            try:
                if path == "/health":
                    self._send_json(200, service.get_health())
                elif path == "/api/v1":
                    self._send_json(200, service.get_api_info())
                elif path == "/api/v1/spacecraft":
                    self._send_json(200, service.list_spacecraft())
                elif path.startswith("/api/v1/spacecraft/"):
                    remainder = path[len("/api/v1/spacecraft/") :].strip("/")
                    parts = [p for p in remainder.split("/") if p]
                    if len(parts) == 1:
                        self._send_json(200, service.get_spacecraft(parts[0]))
                    elif len(parts) == 2 and parts[1] == "channels":
                        self._send_json(200, service.get_workspace_channels(parts[0]))
                    elif len(parts) == 3 and parts[1] == "channels" and parts[2] != "telemetry":
                        raise ApiError(404, "NOT_FOUND", f"Endpoint '{path}' not found.")
                    elif len(parts) == 4 and parts[1] == "channels" and parts[3] == "telemetry":
                        self._send_json(200, service.get_workspace_telemetry(parts[0], parts[2]))
                    elif len(parts) == 2 and parts[1] == "incidents":
                        self._send_json(200, service.get_workspace_incidents(parts[0]))
                    elif len(parts) == 2 and parts[1] == "health":
                        self._send_json(200, service.get_workspace_health(parts[0]))
                    elif len(parts) == 2 and parts[1] == "reasoning":
                        self._send_json(200, service.get_workspace_reasoning(parts[0]))
                    elif len(parts) == 2 and parts[1] == "reports":
                        self._send_json(200, service.get_workspace_reports(parts[0]))
                    else:
                        raise ApiError(404, "NOT_FOUND", f"Endpoint '{path}' not found.")
                elif path.startswith("/api/v1/analysis/"):
                    remainder = path[len("/api/v1/analysis/") :].strip("/")
                    parts = [p for p in remainder.split("/") if p]
                    if len(parts) == 1:
                        self._send_json(200, service.get_analysis(parts[0]))
                    elif len(parts) == 3 and parts[1] == "telemetry":
                        self._send_json(200, service.get_channel_telemetry(parts[0], parts[2]))
                    else:
                        raise ApiError(404, "NOT_FOUND", f"Endpoint '{path}' not found.")
                else:
                    self._send_error_json(404, "NOT_FOUND", f"Endpoint '{path}' not found.")
            except ApiError as exc:
                self._send_error_json(exc.status_code, exc.error_code, exc.message)
            except Exception:
                self._send_error_json(500, "INTERNAL_ERROR", "An internal server error occurred.")

        def do_POST(self) -> None:
            path = urlparse(self.path).path
            try:
                if path != "/api/v1/analysis/run":
                    self._send_error_json(404, "NOT_FOUND", f"Endpoint '{path}' not found.")
                    return

                content_length = int(self.headers.get("Content-Length", "0"))
                raw_body = self.rfile.read(content_length) if content_length > 0 else b"{}"
                try:
                    payload = json.loads(raw_body.decode("utf-8"))
                except (UnicodeDecodeError, json.JSONDecodeError) as exc:
                    raise ApiError(400, "INVALID_JSON", "Malformed JSON request body.") from exc

                req = parse_analysis_request(payload)
                result = service.run_analysis(req)
                self._send_json(200, result)
            except ApiError as exc:
                self._send_error_json(exc.status_code, exc.error_code, exc.message)
            except Exception:
                self._send_error_json(500, "INTERNAL_ERROR", "An internal server error occurred.")

    return OrbitRequestHandler
