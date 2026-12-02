"""Typed graph state."""

from __future__ import annotations

import operator
from typing import Annotated, Any, TypedDict


class AgentState(TypedDict, total=False):
    # inputs (tenant_id comes from the authenticated principal, never the body)
    tenant_id: str
    request_id: str
    brief: str
    capability: str
    # outputs
    status: str  # running | rejected | blocked | succeeded | failed
    errors: list[str]
    plan: list[str]
    policy: dict[str, Any]
    artifact: dict[str, Any] | None
    evaluation: dict[str, Any]
    trace: Annotated[list[str], operator.add]
