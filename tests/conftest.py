"""Shared CPython test fixtures.

These fixtures exercise the same application code that runs inside the
Cloudflare Python Worker, but against an in-memory SQLite database that
implements the same small async interface as ``persistence.d1.D1Database``.
CPython results are NOT Worker-runtime evidence; see tests/worker/.
"""

from __future__ import annotations

import sqlite3
from pathlib import Path
from types import SimpleNamespace

import pytest

MIGRATIONS = sorted((Path(__file__).parent.parent / "migrations").glob("*.sql"))


class SQLiteDatabase:
    """Async facade over sqlite3 mirroring persistence.d1.D1Database."""

    def __init__(self) -> None:
        self._conn = sqlite3.connect(":memory:")
        self._conn.row_factory = sqlite3.Row
        for path in MIGRATIONS:
            self._conn.executescript(path.read_text())

    async def all(self, sql: str, params: tuple | list = ()) -> list[dict]:
        cur = self._conn.execute(sql, tuple(params))
        rows = [dict(r) for r in cur.fetchall()]
        self._conn.commit()
        return rows

    async def run(self, sql: str, params: tuple | list = ()) -> int:
        cur = self._conn.execute(sql, tuple(params))
        self._conn.commit()
        return cur.rowcount


@pytest.fixture
def db() -> SQLiteDatabase:
    return SQLiteDatabase()


@pytest.fixture
def env() -> SimpleNamespace:
    return SimpleNamespace(
        KILL_SWITCH="off",
        MAX_COST_USD_PER_JOB="0",
        REAL_PROVIDERS_ENABLED="false",
        AUTH_SIGNING_KEY="unit-test-signing-key-0123456789abcdef",
    )
