"""Thin async wrapper over the Worker D1 binding (``env.DB``).

Exposes ``all(sql, params) -> list[dict]`` and ``run(sql, params) -> changes``.
Always parameterized; Python ``None`` is converted to JS ``null`` because a
Python None crosses the FFI as ``undefined``, which D1 rejects.
"""

from __future__ import annotations

from typing import Any, Sequence


def _to_js_params(params: Sequence[Any]) -> list[Any]:
    try:
        from pyodide.ffi import jsnull  # type: ignore[import-not-found]
    except ImportError:  # CPython (tests use a different backend)
        jsnull = None
    return [jsnull if p is None else p for p in params]


def _to_py(value: Any) -> Any:
    if hasattr(value, "to_py"):
        try:
            from workers.utils import _jsnull_to_none  # noqa: F401
        except Exception:
            pass
        return value.to_py()
    return value


class D1Database:
    def __init__(self, binding: Any) -> None:
        self._db = binding

    def _stmt(self, sql: str, params: Sequence[Any]):
        stmt = self._db.prepare(sql)
        if params:
            stmt = stmt.bind(*_to_js_params(params))
        return stmt

    async def all(self, sql: str, params: Sequence[Any] = ()) -> list[dict]:
        result = _to_py(await self._stmt(sql, params).all())
        rows = result.get("results", []) if isinstance(result, dict) else getattr(result, "results", [])
        out = []
        for row in rows or []:
            row = _to_py(row)
            out.append({k: (None if type(v).__name__ in ("JsNull", "JsUndefined") else v) for k, v in dict(row).items()})
        return out

    async def run(self, sql: str, params: Sequence[Any] = ()) -> int:
        result = _to_py(await self._stmt(sql, params).run())
        meta = result.get("meta", {}) if isinstance(result, dict) else {}
        return int((meta or {}).get("changes", 0) or 0)
