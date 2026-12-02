"""Runtime compatibility helpers for Cloudflare Python Workers (Pyodide).

``install_runtime_shims()`` MUST run before ``langgraph`` is imported.
It is a no-op on CPython where the native extensions are installed.
"""

from __future__ import annotations

import sys


def install_runtime_shims() -> str:
    """Register pure-Python fallbacks for native modules missing on Pyodide.

    Returns ``"native"`` if real ``ormsgpack`` is importable, else ``"shim"``.
    """
    try:
        import ormsgpack  # noqa: F401

        if not getattr(ormsgpack, "__version__", "").endswith("orvethen.shim"):
            return "native"
        return "shim"
    except ImportError:
        from compat import ormsgpack_shim

        sys.modules["ormsgpack"] = ormsgpack_shim
        return "shim"
