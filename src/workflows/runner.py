"""Job execution step, called from the Python Workflow ``run`` step.

Workflows owns durability (retries, persistence of step results); LangGraph
owns reasoning. This function is idempotent so a retried or replayed step
never double-charges usage or regresses a terminal job.
"""

from __future__ import annotations

from typing import Any

from graph.builder import build_graph, run_agent
from persistence.jobs import TERMINAL, JobRepository
from services.config import Settings


async def execute_job(repo: JobRepository, settings: Settings, tenant_id: str, job_id: str, *, checkpointer: Any = None) -> dict:
    job = await repo.get(tenant_id, job_id)
    if job is None:
        return {"status": "not_found"}
    if job["status"] in TERMINAL:
        return {"status": job["status"], "replayed": True}
    if not await repo.mark_running(tenant_id, job_id):
        latest = await repo.get(tenant_id, job_id)
        return {"status": latest["status"] if latest else "not_found", "replayed": True}

    graph = build_graph(settings, checkpointer=checkpointer)
    out = await run_agent(graph, brief=job["brief"], capability=job["capability"], tenant_id=tenant_id, request_id=job_id, thread_id=f"job-{job_id}")
    status = out.get("status", "failed")
    if status not in TERMINAL:
        status = "failed"
    artifact = out.get("artifact") or None
    artifact_key = f"{tenant_id}/{job_id}/{artifact['sha256'][:16]}" if artifact else None
    result = {"plan": out.get("plan"), "policy": out.get("policy"), "artifact": artifact, "evaluation": out.get("evaluation"), "errors": out.get("errors")}
    if await repo.finish(tenant_id, job_id, status, result=result, error=None if status == "succeeded" else (out.get("policy") or {}).get("reason") or "; ".join(out.get("errors") or []) or None, artifact_key=artifact_key):
        if artifact:
            await repo.record_usage(tenant_id, job_id, artifact["provider"], artifact["cost_usd"])
        await repo.audit(tenant_id, job_id, "workflow", "job.execute", job_id, status, {"provider": (out.get("policy") or {}).get("provider_id")})
    return {"status": status}
