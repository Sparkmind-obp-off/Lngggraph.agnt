"""Deterministic mock generation adapter exposed as a LangChain tool."""

from __future__ import annotations

import hashlib

from langchain_core.tools import StructuredTool
from pydantic import BaseModel, Field

_MIME = {"image": "image/png", "video": "video/mp4", "audio": "audio/mpeg", "text": "text/plain"}


class MockGenerateInput(BaseModel):
    capability: str = Field(pattern=r"^(image|video|audio|text)$")
    brief: str = Field(min_length=1, max_length=2000)
    tenant_id: str = Field(min_length=1, max_length=64)


async def _mock_generate(capability: str, brief: str, tenant_id: str) -> dict:
    digest = hashlib.sha256(f"{tenant_id}|{capability}|{brief}".encode()).hexdigest()
    return {
        "provider": f"mock-{capability}",
        "uri": f"mock://{capability}/{digest[:16]}",
        "mime_type": _MIME[capability],
        "sha256": digest,
        "size_bytes": 1024 + int(digest[:4], 16) % 4096,
        "cost_usd": 0.0,
    }


def mock_generate_tool() -> StructuredTool:
    # coroutine= keeps the call on the native async path (no thread executor).
    return StructuredTool.from_function(
        coroutine=_mock_generate,
        name="mock_generate",
        description="Deterministic zero-cost mock media generator.",
        args_schema=MockGenerateInput,
    )
