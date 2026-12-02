"""Pure-Python stand-in for the subset of ``ormsgpack`` used by LangGraph.

Why: ``langgraph-checkpoint>=3.0.1`` hard-depends on ``ormsgpack>=1.12``, a
Rust extension with no Pyodide/PyEmscripten wheel (verified 2026-12-02 against
https://index.pyodide.org/314.0.7 and PyPI). Cloudflare Python Workers cannot
load it. ``langgraph.checkpoint.serde.jsonplus`` only uses ``packb``,
``unpackb``, ``Ext``, ``MsgpackEncodeError`` and six ``OPT_*`` flags.

Unlike a JSON fallback, this shim produces byte-identical MessagePack for the
types LangGraph writes, so checkpoints stay interchangeable between CPython
(real ormsgpack) and the Worker runtime (this shim). Encoding is delegated to
the ``msgpack`` package, which has an official Pyodide wheel.

Semantics mirrored from ormsgpack 1.12/1.13 (verified by tests/unit):
* dict/list/str/int subclasses are serialized natively; exact ``tuple`` is an
  array, tuple subclasses (namedtuple) go to ``default``.
* With the PASSTHROUGH options LangGraph sets, enum, dataclass, datetime and
  UUID values go to ``default``.
* Lone surrogates are replaced with ``?`` (OPT_REPLACE_SURROGATES).
* Integers outside [-2**63, 2**64) and unsupported types raise
  ``MsgpackEncodeError`` (a ``TypeError``).
"""

from __future__ import annotations

import enum
from typing import Any, Callable

import msgpack

__version__ = "1.12.0+orvethen.shim"

# Values copied from ormsgpack 1.13.1 (asserted equal in tests).
OPT_NAIVE_UTC = 1
OPT_NON_STR_KEYS = 2
OPT_OMIT_MICROSECONDS = 4
OPT_PASSTHROUGH_BIG_INT = 8
OPT_PASSTHROUGH_DATACLASS = 16
OPT_PASSTHROUGH_DATETIME = 32
OPT_PASSTHROUGH_SUBCLASS = 64
OPT_PASSTHROUGH_TUPLE = 128
OPT_SERIALIZE_NUMPY = 256
OPT_SERIALIZE_PYDANTIC = 512
OPT_SORT_KEYS = 1024
OPT_UTC_Z = 2048
OPT_PASSTHROUGH_UUID = 4096
OPT_PASSTHROUGH_ENUM = 8192
OPT_DATETIME_AS_TIMESTAMP_EXT = 16384
OPT_REPLACE_SURROGATES = 32768

_MAX_DEPTH = 254
_INT_MIN = -(2**63)
_INT_MAX = 2**64 - 1


class MsgpackEncodeError(TypeError):
    """Raised when an object cannot be serialized."""


class MsgpackDecodeError(ValueError):
    """Raised when bytes cannot be deserialized."""


Ext = msgpack.ExtType


def _encode_str(value: str) -> str:
    try:
        value.encode("utf-8")
        return str(value)
    except UnicodeEncodeError:
        return value.encode("utf-8", "replace").decode("utf-8")


def _convert(obj: Any, default: Callable[[Any], Any] | None, depth: int) -> Any:
    if depth > _MAX_DEPTH:
        raise MsgpackEncodeError("Recursion limit reached")
    if obj is None or obj is True or obj is False:
        return obj
    if isinstance(obj, Ext):
        return obj
    if isinstance(obj, enum.Enum):
        return _via_default(obj, default, depth)
    if isinstance(obj, str):
        return _encode_str(obj)
    if isinstance(obj, int):
        if not _INT_MIN <= obj <= _INT_MAX:
            raise MsgpackEncodeError("Integer exceeds 64-bit range")
        return int(obj)
    if isinstance(obj, float):
        return float(obj)
    if isinstance(obj, (bytes, bytearray, memoryview)):
        return bytes(obj)
    if isinstance(obj, dict):
        out = {}
        for key, val in obj.items():
            if isinstance(key, str) and not isinstance(key, enum.Enum):
                ckey: Any = _encode_str(key)
            else:
                ckey = _convert(key, default, depth + 1)
                if isinstance(ckey, list):
                    ckey = tuple(ckey)
            out[ckey] = _convert(val, default, depth + 1)
        return out
    if isinstance(obj, list) or type(obj) is tuple:
        return [_convert(item, default, depth + 1) for item in obj]
    return _via_default(obj, default, depth)


def _via_default(obj: Any, default: Callable[[Any], Any] | None, depth: int) -> Any:
    if default is None:
        raise MsgpackEncodeError(f"Type is not msgpack serializable: {type(obj).__name__}")
    try:
        converted = default(obj)
    except MsgpackEncodeError:
        raise
    except Exception as exc:  # ormsgpack wraps default() failures
        raise MsgpackEncodeError(
            f"Type is not msgpack serializable: {type(obj).__name__}"
        ) from exc
    return _convert(converted, default, depth + 1)


def packb(obj: Any, /, default: Callable[[Any], Any] | None = None, option: int | None = None) -> bytes:
    """Serialize ``obj`` to MessagePack bytes (ormsgpack-compatible)."""
    converted = _convert(obj, default, 0)
    try:
        return msgpack.packb(converted, use_bin_type=True, strict_types=False)
    except (TypeError, ValueError, OverflowError) as exc:
        raise MsgpackEncodeError(str(exc)) from exc


def unpackb(data: bytes | bytearray | memoryview, /, *, ext_hook: Callable[[int, bytes], Any] | None = None, option: int | None = None) -> Any:
    """Deserialize MessagePack bytes (ormsgpack-compatible)."""
    kwargs: dict[str, Any] = {"raw": False, "strict_map_key": False, "use_list": True}
    if ext_hook is not None:
        kwargs["ext_hook"] = ext_hook
    try:
        return msgpack.unpackb(bytes(data), **kwargs)
    except (msgpack.ExtraData, msgpack.FormatError, msgpack.StackError, ValueError) as exc:
        raise MsgpackDecodeError(str(exc)) from exc
