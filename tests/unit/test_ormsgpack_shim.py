"""The Pyodide ormsgpack shim must be wire-compatible with real ormsgpack
for everything LangGraph's JsonPlusSerializer writes into checkpoints."""

import collections
import datetime as dt
import enum
import uuid
from dataclasses import dataclass

import ormsgpack as real
import pytest
from langchain_core.messages import AIMessage, HumanMessage

from compat import ormsgpack_shim as shim

LG_OPT_NAMES = [
    "OPT_NON_STR_KEYS",
    "OPT_PASSTHROUGH_DATACLASS",
    "OPT_PASSTHROUGH_DATETIME",
    "OPT_PASSTHROUGH_ENUM",
    "OPT_PASSTHROUGH_UUID",
    "OPT_REPLACE_SURROGATES",
]


def _opt(mod):
    v = 0
    for n in LG_OPT_NAMES:
        v |= getattr(mod, n)
    return v


class Color(enum.Enum):
    RED = "red"


class StrEnum(str, enum.Enum):
    A = "a"


@dataclass
class Point:
    x: int
    y: int


NT = collections.namedtuple("NT", "a b")


def _default_factory(mod):
    def default(obj):
        return mod.Ext(7, repr(obj).encode())

    return default


def test_all_option_constants_match_real_ormsgpack():
    for name in dir(real):
        if name.startswith("OPT_"):
            assert getattr(shim, name) == getattr(real, name), name


@pytest.mark.parametrize(
    "value",
    [
        {"a": 1, "b": [1, 2.5, None, True], "c": b"\x00\x01", "d": "teks"},
        {1: "x", None: 1, 2.5: "f"},
        (1, 2, 3),
        [{"nested": {"deep": [1, {"x": "y"}]}}],
        2**63,
        -(2**63),
        bytearray(b"ab"),
        "\ud800x",
        NT(1, 2),
        Color.RED,
        StrEnum.A,
        Point(1, 2),
        {"k": {1, 2}},
        dt.datetime(2026, 1, 1),
        uuid.UUID(int=5),
    ],
    ids=lambda v: type(v).__name__,
)
def test_byte_identical_with_langgraph_options(value):
    a = shim.packb(value, default=_default_factory(shim), option=_opt(shim))
    b = real.packb(value, default=_default_factory(real), option=_opt(real))
    assert a == b


def test_unserializable_raises_encode_error_subclass_of_typeerror():
    with pytest.raises(shim.MsgpackEncodeError):
        shim.packb(object())
    with pytest.raises(shim.MsgpackEncodeError):
        shim.packb(2**64)
    assert issubclass(shim.MsgpackEncodeError, TypeError)


def test_decode_error_is_value_error():
    with pytest.raises(ValueError):
        shim.unpackb(b"\xc1")


def test_recursion_limit():
    x: list = []
    cur = x
    for _ in range(300):
        nxt: list = []
        cur.append(nxt)
        cur = nxt
    with pytest.raises(shim.MsgpackEncodeError):
        shim.packb(x)


@pytest.mark.parametrize(
    "value",
    [
        {"messages": [HumanMessage(content="halo", id="1"), AIMessage(content="ok", id="2")]},
        {"when": dt.datetime(2026, 12, 2, 9, 30, tzinfo=dt.timezone.utc)},
        {"id": uuid.UUID("12345678-1234-5678-1234-567812345678")},
        {"set": {1, 2}, "tuple": (1, "a"), "nested": {"n": [1, 2]}},
    ],
    ids=["messages", "datetime", "uuid", "containers"],
)
def test_langgraph_serializer_cross_compat(value, monkeypatch):
    """Checkpoint bytes written with real ormsgpack decode with the shim and
    vice versa (checkpoints remain portable between CPython and Pyodide)."""
    import langgraph.checkpoint.serde.jsonplus as jp
    from langgraph.checkpoint.serde.jsonplus import JsonPlusSerializer

    serde = JsonPlusSerializer()
    typ, real_bytes = serde.dumps_typed(value)
    assert typ == "msgpack"
    decoded_real = serde.loads_typed(("msgpack", real_bytes))

    monkeypatch.setattr(jp, "ormsgpack", shim)
    shim_typ, shim_bytes = serde.dumps_typed(value)
    assert (shim_typ, shim_bytes) == (typ, real_bytes)
    assert serde.loads_typed(("msgpack", real_bytes)) == decoded_real
    # MessagePack has no tuple type: real ormsgpack and the shim both decode
    # tuples as lists. Everything else must round-trip exactly.
    expected = {k: list(v) if type(v) is tuple else v for k, v in value.items()}
    assert decoded_real == expected


def test_install_prefers_native_on_cpython():
    from compat import install_runtime_shims

    assert install_runtime_shims() == "native"
