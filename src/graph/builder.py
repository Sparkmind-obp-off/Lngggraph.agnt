"""Deterministic agent graph.

validate_input -> plan -> policy_check -> route_mock -> evaluate -> complete
(validate_input / policy_check short-circuit to complete on rejection.)

Worker paths MUST use the async API (``ainvoke`` / ``astream``): LangGraph's
sync Pregel loop submits work to a ThreadPoolExecutor, which Pyodide cannot run.
"""

from __future__ import annotations

import asyncio
from dataclasses import dataclass
from typing import Any

from langgraph.graph import END, START, StateGraph

from graph.components import PLAN_PROMPT, DeterministicPlannerModel, parse_numbered_steps
from graph.state import AgentState
from policy.guard import evaluate_policy
from providers.mock import mock_generate_tool
from providers.registry import CAPABILITIES, ProviderRegistry, default_registry
from services.config import Settings

MAX_BRIEF_CHARS = 2000


@dataclass(frozen=True)
class GraphLimits:
    timeout_s: float = 20.0
    recursion_limit: int = 12


def build_graph(settings: Settings, *, checkpointer: Any = None, registry: ProviderRegistry | None = None, limits: GraphLimits | None = None):
    registry = registry or default_registry()
    model = DeterministicPlannerModel()
    tool = mock_generate_tool()

    async def validate_input(state: AgentState) -> dict:
        errors = []
        brief = state.get("brief") or ""
        if not brief.strip():
            errors.append("brief is required")
        if len(brief) > MAX_BRIEF_CHARS:
            errors.append(f"brief exceeds {MAX_BRIEF_CHARS} characters")
        if state.get("capability") not in CAPABILITIES:
            errors.append(f"capability must be one of {list(CAPABILITIES)}")
        if errors:
            return {"status": "rejected", "errors": errors, "artifact": None, "trace": ["validate_input"]}
        return {"status": "running", "errors": [], "artifact": None, "trace": ["validate_input"]}

    async def plan(state: AgentState) -> dict:
        prompt = await PLAN_PROMPT.ainvoke({"capability": state["capability"], "brief": state["brief"]})
        message = await model.ainvoke(prompt)
        return {"plan": parse_numbered_steps(str(message.content)), "trace": ["plan"]}

    async def policy_check(state: AgentState) -> dict:
        decision = evaluate_policy(settings, state["capability"], registry)
        update: dict = {"policy": decision.to_dict(), "trace": ["policy_check"]}
        if not decision.allowed:
            update["status"] = "blocked"
        return update

    async def route_mock(state: AgentState) -> dict:
        artifact = await tool.ainvoke(
            {"capability": state["capability"], "brief": state["brief"], "tenant_id": state["tenant_id"]}
        )
        return {"artifact": artifact, "trace": ["route_mock"]}

    async def evaluate(state: AgentState) -> dict:
        artifact = state.get("artifact") or {}
        checks = {
            "has_artifact": bool(artifact.get("uri")),
            "zero_cost": artifact.get("cost_usd", 1) <= settings.max_cost_usd_per_job,
            "provider_matches_policy": artifact.get("provider") == state.get("policy", {}).get("provider_id"),
        }
        ok = all(checks.values())
        return {"evaluation": {"passed": ok, "checks": checks}, "status": "succeeded" if ok else "failed", "trace": ["evaluate"]}

    async def complete(state: AgentState) -> dict:
        return {"trace": ["complete"]}

    g = StateGraph(AgentState)
    for name, fn in [("validate_input", validate_input), ("plan", plan), ("policy_check", policy_check), ("route_mock", route_mock), ("evaluate", evaluate), ("complete", complete)]:
        g.add_node(name, fn)
    g.add_edge(START, "validate_input")
    g.add_conditional_edges("validate_input", lambda s: "complete" if s["status"] == "rejected" else "plan", ["plan", "complete"])
    g.add_edge("plan", "policy_check")
    g.add_conditional_edges("policy_check", lambda s: "complete" if s["status"] == "blocked" else "route_mock", ["route_mock", "complete"])
    g.add_edge("route_mock", "evaluate")
    g.add_edge("evaluate", "complete")
    g.add_edge("complete", END)
    compiled = g.compile(checkpointer=checkpointer)
    compiled._orvethen_limits = limits or GraphLimits()  # type: ignore[attr-defined]
    return compiled


async def run_agent(graph, *, brief: str, capability: str, tenant_id: str, request_id: str, thread_id: str | None) -> dict:
    """Run the graph with bounded time/steps. Threads are namespaced by tenant."""
    limits: GraphLimits = getattr(graph, "_orvethen_limits", GraphLimits())
    config: dict = {"recursion_limit": limits.recursion_limit, "configurable": {}}
    if graph.checkpointer is not None:
        config["configurable"]["thread_id"] = f"{tenant_id}:{thread_id or request_id}"
    inputs: AgentState = {"tenant_id": tenant_id, "request_id": request_id, "brief": brief, "capability": capability}
    return await asyncio.wait_for(graph.ainvoke(inputs, config), timeout=limits.timeout_s)
