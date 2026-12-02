"""HTTP contract tests for services.app (runtime-agnostic request handler)."""

import json

import pytest

from services.app import AppDeps, handle
from services.auth import mint_token
from services.config import Settings

KEY = "unit-test-signing-key-0123456789abcdef"
S = Settings(kill_switch=False, real_providers_enabled=False, max_cost_usd_per_job=0.0, signing_key=KEY)


class FakeWorkflow:
    def __init__(self, fail=False):
        self.created = []
        self.fail = fail

    async def start(self, job_id, params):
        if self.fail:
            raise RuntimeError("workflow unavailable")
        self.created.append((job_id, params))
        return f"wf-{job_id}"


def _deps(db, settings=S, wf=None):
    return AppDeps(settings=settings, db=db, workflow=wf, checkpointer=None, runtime="cpython-test", shim_mode="native")


def _auth(tenant="acme", sub="u1"):
    return {"authorization": "Bearer " + mint_token(KEY, tenant_id=tenant, subject=sub, ttl_s=300)}


async def call(deps, method, path, headers=None, body=None):
    raw = json.dumps(body) if isinstance(body, (dict, list)) else (body or "")
    status, payload, hdrs = await handle(deps, method, path, {k.lower(): v for k, v in (headers or {}).items()}, raw)
    assert hdrs["x-request-id"]
    return status, payload


async def test_health_is_public_and_reports_safety_flags(db):
    status, body = await call(_deps(db), "GET", "/health")
    assert status == 200 and body["status"] == "ok"
    assert body["real_providers_enabled"] is False and body["runtime"] == "cpython-test"


async def test_unknown_route_and_method(db):
    assert (await call(_deps(db), "GET", "/nope"))[0] == 404
    assert (await call(_deps(db), "DELETE", "/health"))[0] == 405


@pytest.mark.parametrize("path", ["/api/v1/agent/run", "/api/v1/jobs"])
async def test_protected_routes_require_auth(db, path):
    status, body = await call(_deps(db), "POST", path, body={"brief": "x", "capability": "image"})
    assert status == 401 and "token" in body["error"]["message"]


async def test_agent_run_derives_tenant_from_token_not_body(db):
    status, body = await call(_deps(db), "POST", "/api/v1/agent/run", _auth("acme"), {"brief": "Poster", "capability": "image", "tenant_id": "evil"})
    assert status == 200 and body["status"] == "succeeded" and body["tenant_id"] == "acme"
    audit = await db.all("SELECT tenant_id, action FROM audit_events")
    assert audit == [{"tenant_id": "acme", "action": "agent.run"}]
    usage = await db.all("SELECT tenant_id, provider_id, cost_usd FROM usage_ledger")
    assert usage == [{"tenant_id": "acme", "provider_id": "mock-image", "cost_usd": 0.0}]


@pytest.mark.parametrize("raw", ["not json", "[]", json.dumps({"brief": 5, "capability": "image"}), "x" * 20000])
async def test_agent_run_rejects_bad_payloads(db, raw):
    status, _ = await call(_deps(db), "POST", "/api/v1/agent/run", _auth(), raw)
    assert status in (400, 413)


async def test_agent_run_policy_block_returns_403(db):
    deps = _deps(db, Settings(kill_switch=True, real_providers_enabled=False, max_cost_usd_per_job=0.0, signing_key=KEY))
    status, body = await call(deps, "POST", "/api/v1/agent/run", _auth(), {"brief": "x", "capability": "image"})
    assert status == 403 and body["status"] == "blocked"


async def test_jobs_require_idempotency_key(db):
    status, body = await call(_deps(db, wf=FakeWorkflow()), "POST", "/api/v1/jobs", _auth(), {"brief": "x", "capability": "image"})
    assert status == 400 and "Idempotency-Key" in body["error"]["message"]


async def test_jobs_idempotent_create_start_workflow_once_and_tenant_isolation(db):
    wf = FakeWorkflow()
    deps = _deps(db, wf=wf)
    h = {**_auth("acme"), "idempotency-key": "order-0001"}
    s1, b1 = await call(deps, "POST", "/api/v1/jobs", h, {"brief": "x", "capability": "video"})
    s2, b2 = await call(deps, "POST", "/api/v1/jobs", h, {"brief": "x", "capability": "video"})
    assert (s1, s2) == (202, 200) and b1["id"] == b2["id"] and b2["idempotent_replay"] is True
    assert len(wf.created) == 1 and wf.created[0][1] == {"tenant_id": "acme", "job_id": b1["id"]}
    s3, _ = await call(deps, "POST", "/api/v1/jobs", h, {"brief": "DIFFERENT", "capability": "video"})
    assert s3 == 409
    assert (await call(deps, "GET", f"/api/v1/jobs/{b1['id']}", _auth("acme")))[0] == 200
    assert (await call(deps, "GET", f"/api/v1/jobs/{b1['id']}", _auth("other")))[0] == 404


async def test_job_stays_queued_and_reports_error_if_workflow_unavailable(db):
    deps = _deps(db, wf=FakeWorkflow(fail=True))
    h = {**_auth(), "idempotency-key": "order-0002"}
    status, body = await call(deps, "POST", "/api/v1/jobs", h, {"brief": "x", "capability": "image"})
    assert status == 503 and body["job"]["status"] == "queued"


async def test_errors_do_not_leak_internals(db):
    class Boom:
        async def all(self, *a, **k):
            raise RuntimeError("SELECT secret FROM internal")

        run = all

    status, body = await call(_deps(Boom()), "GET", "/api/v1/jobs/x", _auth())
    assert status == 500 and "secret" not in json.dumps(body)
