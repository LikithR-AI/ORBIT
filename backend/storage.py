"""Small SQLite persistence boundary for ORBIT's local MVP deployment."""

from __future__ import annotations

import json
import os
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from threading import RLock
from typing import Any
from contextlib import contextmanager


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


class OrbitDatabase:
    """Thread-safe SQLite/PostgreSQL store for identities and satellite metadata."""

    def __init__(self, path: str | Path = ":memory:") -> None:
        self.path = str(path)
        self._postgres = self.path.startswith(("postgres://", "postgresql://"))
        if self._postgres:
            try:
                import psycopg
                from psycopg.rows import dict_row
            except ImportError as exc:
                raise RuntimeError("PostgreSQL support requires the psycopg package.") from exc
            self._lock = RLock()
            self._connection = psycopg.connect(self.path, row_factory=dict_row)
            self._create_schema()
            return
        if self.path != ":memory:":
            Path(self.path).parent.mkdir(parents=True, exist_ok=True)
        self._lock = RLock()
        self._connection = sqlite3.connect(self.path, check_same_thread=False)
        self._connection.row_factory = sqlite3.Row
        with self._connection:
            self._connection.execute("PRAGMA foreign_keys = ON")
            if self.path != ":memory:":
                self._connection.execute("PRAGMA journal_mode = WAL")
            self._connection.execute("PRAGMA busy_timeout = 5000")
        self._create_schema()

    @property
    def persistent(self) -> bool:
        return self.path != ":memory:"

    @property
    def storage_mode(self) -> str:
        if self._postgres:
            return "postgresql"
        return "sqlite_persistent" if self.persistent else "in_memory_test"

    @contextmanager
    def _transaction(self):
        """Commit without closing the long-lived PostgreSQL connection."""
        with self._lock:
            try:
                yield
            except Exception:
                self._connection.rollback()
                raise
            else:
                self._connection.commit()

    def _create_schema(self) -> None:
        with self._transaction():
            if self._postgres:
                for statement in (
                    "CREATE TABLE IF NOT EXISTS users (id BIGSERIAL PRIMARY KEY, username TEXT NOT NULL UNIQUE, password_hash TEXT NOT NULL, created_at TEXT NOT NULL)",
                    "CREATE TABLE IF NOT EXISTS sessions (token_hash TEXT PRIMARY KEY, user_id BIGINT NOT NULL REFERENCES users(id) ON DELETE CASCADE, created_at TEXT NOT NULL, expires_at TEXT NOT NULL)",
                    "CREATE INDEX IF NOT EXISTS idx_sessions_expires_at ON sessions(expires_at)",
                    "CREATE TABLE IF NOT EXISTS satellites (spacecraft_id TEXT PRIMARY KEY, payload_json TEXT NOT NULL, created_at TEXT NOT NULL, registered_by BIGINT REFERENCES users(id) ON DELETE SET NULL)",
                ):
                    self._connection.execute(statement)
            else:
                self._connection.executescript(
                    """
                    CREATE TABLE IF NOT EXISTS users (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        username TEXT NOT NULL UNIQUE COLLATE NOCASE,
                        password_hash TEXT NOT NULL,
                        created_at TEXT NOT NULL
                    );
                    CREATE TABLE IF NOT EXISTS sessions (
                        token_hash TEXT PRIMARY KEY,
                        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
                        created_at TEXT NOT NULL,
                        expires_at TEXT NOT NULL
                    );
                    CREATE INDEX IF NOT EXISTS idx_sessions_expires_at ON sessions(expires_at);
                    CREATE TABLE IF NOT EXISTS satellites (
                        spacecraft_id TEXT PRIMARY KEY,
                        payload_json TEXT NOT NULL,
                        created_at TEXT NOT NULL,
                        registered_by INTEGER REFERENCES users(id) ON DELETE SET NULL
                    );
                    """
                )

    def create_user(self, username: str, password_hash: str) -> int | None:
        try:
            with self._transaction():
                if self._postgres:
                    cursor = self._connection.execute(
                        "INSERT INTO users (username, password_hash, created_at) VALUES (%s, %s, %s) RETURNING id",
                        (username, password_hash, utc_now()),
                    )
                    return int(cursor.fetchone()["id"])
                cursor = self._connection.execute(
                    "INSERT INTO users (username, password_hash, created_at) VALUES (?, ?, ?)",
                    (username, password_hash, utc_now()),
                )
                return int(cursor.lastrowid)
        except sqlite3.IntegrityError:
            return None
        except Exception as exc:
            if self._postgres and exc.__class__.__module__.startswith("psycopg"):
                self._connection.rollback()
                return None
            raise

    def get_user(self, username: str) -> sqlite3.Row | None:
        with self._lock:
            query = "SELECT id, username, password_hash FROM users WHERE LOWER(username) = LOWER(%s)" if self._postgres else "SELECT id, username, password_hash FROM users WHERE username = ? COLLATE NOCASE"
            return self._connection.execute(
                query,
                (username,),
            ).fetchone()

    def create_session(self, token_hash: str, user_id: int, expires_at: str) -> None:
        with self._transaction():
            query = "INSERT INTO sessions (token_hash, user_id, created_at, expires_at) VALUES (%s, %s, %s, %s)" if self._postgres else "INSERT INTO sessions (token_hash, user_id, created_at, expires_at) VALUES (?, ?, ?, ?)"
            self._connection.execute(
                query,
                (token_hash, user_id, utc_now(), expires_at),
            )

    def get_session_user(self, token_hash: str) -> sqlite3.Row | None:
        with self._transaction():
            placeholder = "%s" if self._postgres else "?"
            self._connection.execute(f"DELETE FROM sessions WHERE expires_at <= {placeholder}", (utc_now(),))
            return self._connection.execute(
                f"""
                SELECT users.id, users.username
                FROM sessions JOIN users ON users.id = sessions.user_id
                WHERE sessions.token_hash = {placeholder} AND sessions.expires_at > {placeholder}
                """,
                (token_hash, utc_now()),
            ).fetchone()

    def revoke_session(self, token_hash: str) -> None:
        with self._transaction():
            placeholder = "%s" if self._postgres else "?"
            self._connection.execute(f"DELETE FROM sessions WHERE token_hash = {placeholder}", (token_hash,))

    def save_satellite(self, spacecraft_id: str, payload: dict[str, Any], user_id: int | None = None) -> None:
        with self._transaction():
            placeholder = "%s" if self._postgres else "?"
            self._connection.execute(
                f"""
                INSERT INTO satellites (spacecraft_id, payload_json, created_at, registered_by)
                VALUES ({placeholder}, {placeholder}, {placeholder}, {placeholder})
                ON CONFLICT(spacecraft_id) DO UPDATE SET payload_json = excluded.payload_json
                """,
                (spacecraft_id, json.dumps(payload, separators=(",", ":"), sort_keys=True), utc_now(), user_id),
            )

    def list_satellites(self) -> tuple[dict[str, Any], ...]:
        with self._lock:
            rows = self._connection.execute(
                "SELECT payload_json FROM satellites ORDER BY spacecraft_id"
            ).fetchall()
        return tuple(json.loads(row["payload_json"]) for row in rows)

    def close(self) -> None:
        with self._lock:
            self._connection.close()


def default_database_path() -> str:
    return os.environ.get("ORBIT_DB_PATH", "artifacts/orbit.sqlite3")
