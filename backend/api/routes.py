"""HTTP route dispatching for the ORBIT Synthetic-Data MVP API."""

from __future__ import annotations

import json
from http.server import BaseHTTPRequestHandler
from typing import Any
from urllib.parse import urlparse

from backend.api.models import ApiError
from backend.api.schemas import (
    parse_analysis_request,
    parse_assistant_request,
    parse_ml_experiment_request,
    parse_satellite_registration_request,
)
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
                self.send_header("Access-Control-Allow-Headers", "Content-Type, Authorization")
                self.send_header("Vary", "Origin")

        def _send_json(self, status_code: int, payload: dict[str, Any]) -> None:
            body = json.dumps(payload).encode("utf-8")
            self.send_response(status_code)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("X-Frame-Options", "DENY")
            self.send_header("Referrer-Policy", "no-referrer")
            self.send_header("Cache-Control", "no-store")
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

        def _bearer_token(self) -> str | None:
            value = self.headers.get("Authorization", "")
            scheme, separator, token = value.partition(" ")
            if separator and scheme.casefold() == "bearer" and token and len(token) <= 256:
                return token.strip()
            return None

        def _require_auth(self) -> dict[str, Any]:
            user = service.authenticate_token(self._bearer_token())
            if user is None:
                raise ApiError(401, "AUTH_REQUIRED", "A valid bearer session is required.")
            return user

        @staticmethod
        def _credentials(payload: Any) -> tuple[str, str]:
            if not isinstance(payload, dict):
                raise ApiError(400, "INVALID_JSON", "Request body must be a JSON object.")
            username = payload.get("username")
            password = payload.get("password")
            if not isinstance(username, str) or not isinstance(password, str):
                raise ApiError(400, "INVALID_PARAMETER", "username and password are required.")
            return username, password

        def do_GET(self) -> None:
            path = urlparse(self.path).path
            try:
                if path == "/health":
                    self._send_json(200, service.get_health())
                elif path == "/api/v1":
                    self._send_json(200, service.get_api_info())
                elif path == "/api/v1/spacecraft":
                    self._require_auth()
                    self._send_json(200, service.list_spacecraft())
                elif path == "/api/v1/fleet/summary":
                    self._require_auth()
                    self._send_json(200, service.get_fleet_summary())
                elif path.startswith("/api/v1/spacecraft/"):
                    self._require_auth()
                    remainder = path[len("/api/v1/spacecraft/") :].strip("/")
                    parts = [p for p in remainder.split("/") if p]
                    if len(parts) == 1:
                        self._send_json(200, service.get_spacecraft(parts[0]))
                    elif len(parts) == 2 and parts[1] == "knowledge":
                        self._send_json(200, service.get_spacecraft_knowledge(parts[0]))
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
                    self._require_auth()
                    remainder = path[len("/api/v1/analysis/") :].strip("/")
                    parts = [p for p in remainder.split("/") if p]
                    if len(parts) == 1:
                        self._send_json(200, service.get_analysis(parts[0]))
                    elif len(parts) == 3 and parts[1] == "telemetry":
                        self._send_json(200, service.get_channel_telemetry(parts[0], parts[2]))
                    else:
                        raise ApiError(404, "NOT_FOUND", f"Endpoint '{path}' not found.")
                elif path.startswith("/api/v1/ml/experiment/"):
                    self._require_auth()
                    experiment_id = path[len("/api/v1/ml/experiment/") :].strip("/")
                    if not experiment_id:
                        raise ApiError(404, "NOT_FOUND", f"Endpoint '{path}' not found.")
                    self._send_json(200, service.get_ml_experiment(experiment_id))
                else:
                    self._send_error_json(404, "NOT_FOUND", f"Endpoint '{path}' not found.")
            except ApiError as exc:
                self._send_error_json(exc.status_code, exc.error_code, exc.message)
            except Exception:
                self._send_error_json(500, "INTERNAL_ERROR", "An internal server error occurred.")

        def do_POST(self) -> None:
            path = urlparse(self.path).path
            try:
                if path not in (
                    "/api/v1/spacecraft",
                    "/api/v1/analysis/run",
                    "/api/v1/assistant/query",
                    "/api/v1/ml/experiment/run",
                    "/api/v1/auth/register",
                    "/api/v1/auth/login",
                    "/api/v1/auth/logout",
                ):
                    self._send_error_json(404, "NOT_FOUND", f"Endpoint '{path}' not found.")
                    return

                content_length = int(self.headers.get("Content-Length", "0"))
                raw_body = self.rfile.read(content_length) if content_length > 0 else b"{}"
                try:
                    payload = json.loads(raw_body.decode("utf-8"))
                except (UnicodeDecodeError, json.JSONDecodeError) as exc:
                    raise ApiError(400, "INVALID_JSON", "Malformed JSON request body.") from exc

                if path == "/api/v1/auth/register":
                    username, password = self._credentials(payload)
                    self._send_json(200, service.register_user(username, password))
                    return
                elif path == "/api/v1/auth/login":
                    username, password = self._credentials(payload)
                    self._send_json(200, service.login_user(username, password))
                    return
                elif path == "/api/v1/auth/logout":
                    self._require_auth()
                    service.logout_user(self._bearer_token())
                    self._send_json(200, {"logged_out": True})
                    return
                else:
                    self._require_auth()

                if path == "/api/v1/spacecraft":
                    req = parse_satellite_registration_request(payload)
                    result = service.register_spacecraft(req)
                elif path == "/api/v1/analysis/run":
                    req = parse_analysis_request(payload)
                    result = service.run_analysis(req)
                elif path == "/api/v1/assistant/query":
                    req = parse_assistant_request(payload)
                    result = service.answer_assistant(req.query, req.spacecraft_id)
                else:
                    req = parse_ml_experiment_request(payload)
                    result = service.run_ml_experiment(req)
                self._send_json(200, result)
            except ApiError as exc:
                self._send_error_json(exc.status_code, exc.error_code, exc.message)
            except Exception:
                self._send_error_json(500, "INTERNAL_ERROR", "An internal server error occurred.")

    return OrbitRequestHandler
