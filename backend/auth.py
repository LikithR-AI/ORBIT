"""Password and bearer-session primitives for the local ORBIT API."""

from __future__ import annotations

import base64
import hashlib
import hmac
import re
import secrets
from datetime import datetime, timedelta, timezone
from typing import Any

from backend.storage import OrbitDatabase


_PASSWORD_ITERATIONS = 310_000
_USERNAME_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._@-]{2,127}$")


def hash_password(password: str) -> str:
    salt = secrets.token_bytes(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, _PASSWORD_ITERATIONS)
    return "pbkdf2_sha256${}${}${}".format(
        _PASSWORD_ITERATIONS,
        base64.urlsafe_b64encode(salt).decode("ascii"),
        base64.urlsafe_b64encode(digest).decode("ascii"),
    )


def verify_password(password: str, encoded: str) -> bool:
    try:
        scheme, iterations, salt_text, digest_text = encoded.split("$", 3)
        if scheme != "pbkdf2_sha256":
            return False
        salt = base64.urlsafe_b64decode(salt_text.encode("ascii"))
        expected = base64.urlsafe_b64decode(digest_text.encode("ascii"))
        actual = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, int(iterations))
        return hmac.compare_digest(actual, expected)
    except (ValueError, TypeError):
        return False


class AuthService:
    def __init__(self, database: OrbitDatabase, session_hours: int = 8) -> None:
        self._database = database
        self._session_hours = session_hours

    def register(self, username: str, password: str) -> dict[str, str]:
        username = username.strip()
        self._validate_credentials(username, password)
        user_id = self._database.create_user(username, hash_password(password))
        if user_id is None:
            raise ValueError("That username is already registered.")
        return self._session_response(user_id, username)

    def login(self, username: str, password: str) -> dict[str, str]:
        username = username.strip()
        row = self._database.get_user(username)
        if row is None or not verify_password(password, row["password_hash"]):
            raise ValueError("Invalid username or password.")
        return self._session_response(int(row["id"]), str(row["username"]))

    def validate_token(self, token: str | None) -> dict[str, Any] | None:
        if not token or len(token) > 256:
            return None
        token_hash = hashlib.sha256(token.encode("utf-8")).hexdigest()
        row = self._database.get_session_user(token_hash)
        return {"id": int(row["id"]), "username": str(row["username"])} if row else None

    def revoke(self, token: str | None) -> None:
        if token:
            self._database.revoke_session(hashlib.sha256(token.encode("utf-8")).hexdigest())

    def _session_response(self, user_id: int, username: str) -> dict[str, str]:
        token = secrets.token_urlsafe(32)
        expires = datetime.now(timezone.utc) + timedelta(hours=self._session_hours)
        self._database.create_session(
            hashlib.sha256(token.encode("utf-8")).hexdigest(), user_id, expires.isoformat()
        )
        return {"token": token, "username": username, "expires_at": expires.isoformat()}

    @staticmethod
    def _validate_credentials(username: str, password: str) -> None:
        if not _USERNAME_RE.fullmatch(username):
            raise ValueError("Username must be 3-128 characters and use letters, numbers, '.', '_', '@' or '-'.")
        if not isinstance(password, str) or len(password) < 10 or len(password) > 256:
            raise ValueError("Password must be between 10 and 256 characters.")
        if not any(char.isalpha() for char in password) or not any(char.isdigit() for char in password):
            raise ValueError("Password must contain at least one letter and one number.")
