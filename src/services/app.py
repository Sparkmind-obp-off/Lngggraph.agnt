"""Runtime-agnostic HTTP application.

``handle()`` takes plain Python values and returns ``(status, body, headers)``
so the same code is exercised by CPython unit tests and the Worker entrypoint.
"""

from __future__ import annotations

import json
import logging
import re
import uuid
from dataclasses import dataclass
from typing import Any, Protocol

from graph.builder import build_graph, run_agent
from persistence.jobs import IdempotencyConflict, JobRepository
from services.auth import AuthError, Principal, verify_bearer
from services.config import Settings

logger = logging.getLogger("orvethen")
MAX_BODY_BYTES = 16 * 1024
_IDEM_RE = re.compile(r"^[A-Za-z0-9_.:-]{8,128}$")
_JOB_PATH = re.compile(r"^/api/v1/jobs/([A-Za-z0-9-]{1,64})$")


class WorkflowStarter(Protocol):
    async def start(self, job_id: str, params: dict) -> str: ...


@dataclass
class AppDeps:
    settings: Settings
    db: Any
    workflow: WorkflowStarter | None
    checkpointer: Any
    runtime: str
    shim_mode: str


class HttpError(Exception):
    def __init__(self, status: int, message: str, extra: dict | None = None):
        super().__init__(message)
        self.status, self.message, self.extra = status, message, extra or {}


def _parse_body(raw: str) -> dict:
    if len(raw.encode()) > MAX_BODY_BYTES:
        raise HttpError(413, f"body exceeds {MAX_BODY_BYTES} bytes")
    try:
        body = json.loads(raw or "")
    except ValueError:
        raise HttpError(400, "body must be valid JSON") from None
    if not isinstance(body, dict):
        raise HttpError(400, "body must be a JSON object")
    if not isinstance(body.get("brief"), str) or not isinstance(body.get("capability"), str):
        raise HttpError(400, "brief and capability must be strings")
    return body


def _auth(deps: AppDeps, headers: dict) -> Principal:
    try:
        return verify_bearer(headers.get("authorization"), deps.settings.signing_key)
    except AuthError as exc:
        raise HttpError(401, str(exc)) from None


async def _agent_run(deps: AppDeps, headers: dict, raw: str, rid: str) -> tuple[int, dict]:
    principal = _auth(deps, headers)
    body = _parse_body(raw)
    graph = build_graph(deps.settings, checkpointer=deps.checkpointer)
    thread = body.get("thread_id") if isinstance(body.get("thread_id"), str) and len(body["thread_id"]) <= 64 else None
    out = await run_agent(graph, brief=body["brief"], capability=body["capability"], tenant_id=principal.tenant_id, request_id=rid, thread_id=thread)
    repo = JobRepository(deps.db)
    artifact = out.get("artifact")
    if artifact:
        await repo.record_usage(principal.tenant_id, None, artifact["provider"], artifact["cost_usd"])
    await repo.audit(principal.tenant_id, rid, principal.subject, "agent.run", None, out.get("status", "unknown"), {"capability": body["capability"], "policy": (out.get("policy") or {}).get("reason")})
    status = {"succeeded": 200, "rejected": 400, "blocked": 403}.get(out.get("status"), 500)
    payload = {k: out.get(k) for k in ("status", "trace", "plan", "policy", "artifact", "evaluation", "errors")}
    payload["tenant_id"] = principal.tenant_id
    return status, payload


async def _create_job(deps: AppDeps, headers: dict, raw: str, rid: str) -> tuple[int, dict]:
    principal = _auth(deps, headers)
    key = headers.get("idempotency-key") or ""
    if not _IDEM_RE.match(key):
        raise HttpError(400, "Idempotency-Key header required (8-128 chars of [A-Za-z0-9_.:-])")
    body = _parse_body(raw)
    if len(body["brief"]) > 2000 or not body["brief"].strip():
        raise HttpError(400, "brief must be 1-2000 characters")
    repo = JobRepository(deps.db)
    try:
        job, created = await repo.create_or_get(principal.tenant_id, key, body["capability"], body["brief"], job_id=str(uuid.uuid4()))
    except IdempotencyConflict:
        raise HttpError(409, "Idempotency-Key reused with a different request body") from None
    if not created:
        return 200, {**job, "idempotent_replay": True}
    await repo.audit(principal.tenant_id, rid, principal.subject, "job.create", job["id"], "accepted", {"capability": body["capability"]})
    if deps.workflow is None:
        raise HttpError(503, "durable job runner not configured", {"job": job})
    try:
        instance_id = await deps.workflow.start(job["id"], {"tenant_id": principal.tenant_id, "job_id": job["id"]})
    except Exception:
        logger.exception("workflow start failed request_id=%s", rid)
        raise HttpError(503, "durable job runner unavailable; job remains queued", {"job": job}) from None
    await repo.attach_workflow(principal.tenant_id, job["id"], instance_id)
    return 202, {**job, "workflow_instance_id": instance_id, "idempotent_replay": False}


async def handle(deps: AppDeps, method: str, path: str, headers: dict, raw: str) -> tuple[int, dict, dict]:
    rid = str(uuid.uuid4())
    out_headers = {"x-request-id": rid, "cache-control": "no-store"}
    try:
        if path == "/health":
            if method != "GET":
                raise HttpError(405, "method not allowed")
            return 200, {"status": "ok", "service": "orvethen-runtime", "runtime": deps.runtime, "ormsgpack": deps.shim_mode,
                         "kill_switch": deps.settings.kill_switch, "real_providers_enabled": False,
                         "auth_configured": deps.settings.signing_key is not None}, out_headers
        if path == "/api/v1/agent/run":
            if method != "POST":
                raise HttpError(405, "method not allowed")
            status, body = await _agent_run(deps, headers, raw, rid)
            return status, body, out_headers
        if path == "/api/v1/jobs":
            if method != "POST":
                raise HttpError(405, "method not allowed")
            status, body = await _create_job(deps, headers, raw, rid)
            return status, body, out_headers
        m = _JOB_PATH.match(path)
        if m:
            if method != "GET":
                raise HttpError(405, "method not allowed")
            principal = _auth(deps, headers)
            job = await JobRepository(deps.db).get(principal.tenant_id, m.group(1))
            if job is None:
                raise HttpError(404, "job not found")
            return 200, job, out_headers
        raise HttpError(404, "not found")
    except HttpError as exc:
        return exc.status, {"error": {"message": exc.message, "request_id": rid}, **exc.extra}, out_headers
    except Exception:
        logger.exception("unhandled error request_id=%s", rid)
        return 500, {"error": {"message": "internal error", "request_id": rid}}, out_headers
