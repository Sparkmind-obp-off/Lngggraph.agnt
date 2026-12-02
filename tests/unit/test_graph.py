"""M1/M2: deterministic LangGraph graph with LangChain components in nodes."""

import asyncio

import pytest
from langgraph.checkpoint.memory import InMemorySaver

from graph.builder import GraphLimits, build_graph, run_agent
from services.config import Settings

SETTINGS = Settings(kill_switch=False, real_providers_enabled=False, max_cost_usd_per_job=0.0, signing_key="k" * 32)


async def _run(brief="Poster kopi pagi", capability="image", settings=SETTINGS, **kw):
    graph = build_graph(settings, checkpointer=kw.pop("checkpointer", None))
    return await run_agent(graph, brief=brief, capability=capability, tenant_id="t1", request_id="r1", thread_id=kw.pop("thread_id", None))


async def test_happy_path_visits_nodes_in_order():
    out = await _run()
    assert out["status"] == "succeeded"
    assert out["trace"] == ["validate_input", "plan", "policy_check", "route_mock", "evaluate", "complete"]


async def test_output_is_deterministic():
    a, b = await _run(), await _run()
    assert a["artifact"] == b["artifact"]
    assert a["plan"] == b["plan"]
    assert a["artifact"]["provider"] == "mock-image"
    assert a["artifact"]["cost_usd"] == 0


async def test_langchain_model_and_tool_ran_inside_nodes():
    out = await _run(capability="audio")
    assert out["plan"][0].startswith("1.")  # produced by LangChain chat model in plan node
    assert out["artifact"]["uri"].startswith("mock://audio/")  # produced by LangChain tool in route_mock


@pytest.mark.parametrize("brief,capability", [("", "image"), ("x" * 2001, "image"), ("ok", "nuclear")])
async def test_invalid_input_is_rejected_without_calling_provider(brief, capability):
    out = await _run(brief=brief, capability=capability)
    assert out["status"] == "rejected"
    assert "route_mock" not in out["trace"]
    assert out.get("artifact") is None


async def test_kill_switch_blocks_provider():
    s = Settings(kill_switch=True, real_providers_enabled=False, max_cost_usd_per_job=0.0, signing_key="k" * 32)
    out = await _run(settings=s)
    assert out["status"] == "blocked"
    assert out["policy"]["reason"] == "kill_switch_on"
    assert "route_mock" not in out["trace"]


async def test_checkpoint_persists_per_thread():
    saver = InMemorySaver()
    out = await _run(checkpointer=saver, thread_id="thread-a")
    graph = build_graph(SETTINGS, checkpointer=saver)
    snap = await graph.aget_state({"configurable": {"thread_id": "t1:thread-a"}})
    assert snap.values["status"] == out["status"] == "succeeded"
    other = await graph.aget_state({"configurable": {"thread_id": "t2:thread-a"}})
    assert other.values == {}


async def test_timeout_is_enforced():
    graph = build_graph(SETTINGS, limits=GraphLimits(timeout_s=0.0))
    with pytest.raises(asyncio.TimeoutError):
        await run_agent(graph, brief="x", capability="image", tenant_id="t", request_id="r", thread_id=None)


def test_graph_module_does_not_use_sync_invoke():
    import inspect

    import graph.builder as b

    src = inspect.getsource(b)
    assert ".invoke(" not in src and ".stream(" not in src
