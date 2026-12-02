"""Cloudflare Python Worker entrypoint.

Exports:
* ``Default``  - HTTP API (WorkerEntrypoint)
* ``JobWorkflow`` - durable job lifecycle (WorkflowEntrypoint)

``install_runtime_shims()`` must run before anything imports ``langgraph``.
"""

from compat import install_runtime_shims

SHIM_MODE = install_runtime_shims()

import json  # noqa: E402
from urllib.parse import urlparse  # noqa: E402

from workers import Response, WorkerEntrypoint, WorkflowEntrypoint  # noqa: E402

from persistence.d1 import D1Database  # noqa: E402
from persistence.jobs import JobRepository  # noqa: E402
from services.app import AppDeps, handle  # noqa: E402
from services.config import Settings  # noqa: E402
from workflows.runner import execute_job  # noqa: E402

RUNTIME = "cloudflare-python-worker"


def _checkpointer(env):
    """LangGraph checkpointer backed by the D1 binding (None if unbound)."""
    binding = getattr(env, "DB", None)
    if binding is None:
        return None
    from langgraph_checkpoint_cloudflare_d1.worker import WorkerCloudflareD1Saver

    return WorkerCloudflareD1Saver(binding)


class _WorkflowStarter:
    def __init__(self, binding):
        self._binding = binding

    async def start(self, job_id: str, params: dict) -> str:
        # Instance id == job id: Workflows rejects duplicate ids, which gives a
        # second idempotency layer if a create is ever retried.
        instance = await self._binding.create(id=job_id, params=params)
        return str(instance.id)


class Default(WorkerEntrypoint):
    async def fetch(self, request):
        env = self.env
        settings = Settings.from_env(env)
        wf_binding = getattr(env, "JOB_WORKFLOW", None)
        deps = AppDeps(
            settings=settings,
            db=D1Database(env.DB),
            workflow=_WorkflowStarter(wf_binding) if wf_binding is not None else None,
            checkpointer=_checkpointer(env),
            runtime=RUNTIME,
            shim_mode=SHIM_MODE,
        )
        method = str(request.method).upper()
        headers = {k.lower(): v for k, v in request.headers.items()}
        raw = await request.text() if method in ("POST", "PUT", "PATCH") else ""
        status, body, out_headers = await handle(deps, method, urlparse(request.url).path, headers, raw)
        return Response(json.dumps(body), status=status, headers={"content-type": "application/json", **out_headers})


class JobWorkflow(WorkflowEntrypoint):
    async def run(self, event, step):
        payload = event["payload"] if isinstance(event, dict) else event.payload
        tenant_id, job_id = str(payload["tenant_id"]), str(payload["job_id"])

        @step.do("execute_job", config={"retries": {"limit": 2, "delay": "2 seconds", "backoff": "exponential"}, "timeout": "60 seconds"})
        async def run_job():
            repo = JobRepository(D1Database(self.env.DB))
            return await execute_job(repo, Settings.from_env(self.env), tenant_id, job_id, checkpointer=_checkpointer(self.env))

        return await run_job()
