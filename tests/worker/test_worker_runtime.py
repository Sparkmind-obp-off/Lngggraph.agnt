"""Integration tests against the ACTUAL local Python Worker runtime.

Requires `uv run pywrangler dev --port 8787` (see scripts/run_worker_tests.sh).
This is the Pyodide/workerd evidence; CPython unit tests are not.
"""

from __future__ import annotations

import concurrent.futures
import json
import os
import subprocess
import time
import urllib.error
import urllib.request
import uuid
from pathlib import Path

import pytest

from services.auth import mint_token

ROOT = Path(__file__).resolve().parents[2]
BASE = os.environ.get("WORKER_BASE_URL", "http://127.0.0.1:8787")


def _key() -> str:
    for line in (ROOT / ".dev.vars").read_text().splitlines():
        if line.startswith("AUTH_SIGNING_KEY="):
            return line.split("=", 1)[1].strip()
    raise RuntimeError("AUTH_SIGNING_KEY missing from .dev.vars")


KEY = _key()


def req(method, path, body=None, tenant="acme", headers=None, auth=True):
    h = {"content-type": "application/json", **(headers or {})}
    if auth:
        h["authorization"] = "Bearer " + mint_token(KEY, tenant_id=tenant, subject="tester", ttl_s=300)
    data = json.dumps(body).encode() if body is not None else None
    r = urllib.request.Request(BASE + path, data=data, method=method, headers=h)
    try:
        with urllib.request.urlopen(r, timeout=60) as resp:
            return resp.status, json.loads(resp.read()), dict(resp.headers)
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read() or b"{}"), dict(e.headers)


def d1(sql: str) -> list[dict]:
    out = subprocess.run(
        ["uv", "run", "pywrangler", "d1", "execute", "DB", "--local", "--json", "--command", sql],
        cwd=ROOT, capture_output=True, text=True, timeout=120,
    )
    assert out.returncode == 0, out.stderr[-2000:]
    start = out.stdout.index("[")
    return json.loads(out.stdout[start:])[0]["results"]


def test_health_runs_in_python_worker_with_shim():
    status, body, headers = req("GET", "/health", auth=False)
    assert status == 200
    assert body["runtime"] == "cloudflare-python-worker"
    assert body["ormsgpack"] == "shim"  # proves Pyodide path, not CPython
    assert body["real_providers_enabled"] is False
    assert headers.get("x-request-id") or headers.get("X-Request-Id")


def test_auth_required():
    assert req("POST", "/api/v1/agent/run", {"brief": "x", "capability": "image"}, auth=False)[0] == 401


def test_langgraph_ainvoke_with_langchain_nodes_in_worker():
    status, body, _ = req("POST", "/api/v1/agent/run", {"brief": "Poster kopi pagi", "capability": "image", "tenant_id": "evil"})
    assert status == 200, body
    assert body["trace"] == ["validate_input", "plan", "policy_check", "route_mock", "evaluate", "complete"]
    assert body["plan"][0].startswith("1. Interpret brief")  # LangChain prompt + chat model
    assert body["artifact"]["uri"].startswith("mock://image/")  # LangChain StructuredTool
    assert body["artifact"]["cost_usd"] == 0
    assert body["tenant_id"] == "acme"


def test_validation_rejects_in_worker():
    status, body, _ = req("POST", "/api/v1/agent/run", {"brief": "", "capability": "nuclear"})
    assert status == 400 and body["status"] == "rejected"


def test_d1_checkpointer_persists_and_resumes_thread_and_isolates_tenants():
    thread = "th-" + uuid.uuid4().hex[:8]
    s1, b1, _ = req("POST", "/api/v1/agent/run", {"brief": "satu", "capability": "text", "thread_id": thread})
    assert s1 == 200 and len(b1["trace"]) == 6
    # Second request on the same thread is a NEW Worker invocation; the prior
    # state can only come from D1 (aget_tuple). trace uses an add-reducer.
    s2, b2, _ = req("POST", "/api/v1/agent/run", {"brief": "dua", "capability": "text", "thread_id": thread})
    assert s2 == 200 and len(b2["trace"]) == 12, b2["trace"]
    # Same thread id under another tenant must not see acme's checkpoint.
    s3, b3, _ = req("POST", "/api/v1/agent/run", {"brief": "tiga", "capability": "text", "thread_id": thread}, tenant="globex")
    assert s3 == 200 and len(b3["trace"]) == 6
    rows = d1(f"SELECT thread_id, COUNT(*) AS n FROM checkpoints WHERE thread_id LIKE '%:{thread}' GROUP BY thread_id ORDER BY thread_id")
    assert [r["thread_id"] for r in rows] == [f"acme:{thread}", f"globex:{thread}"]
    assert all(r["n"] > 0 for r in rows)
    writes = d1(f"SELECT COUNT(*) AS n FROM writes WHERE thread_id = 'acme:{thread}'")
    assert writes[0]["n"] > 0


def test_jobs_idempotency_concurrency_and_workflow_completion():
    key = "it-" + uuid.uuid4().hex
    body = {"brief": "Video promo 10 detik", "capability": "video"}
    with concurrent.futures.ThreadPoolExecutor(max_workers=5) as ex:
        results = list(ex.map(lambda _: req("POST", "/api/v1/jobs", body, headers={"idempotency-key": key}), range(5)))
    statuses = sorted(r[0] for r in results)
    ids = {r[1]["id"] for r in results}
    assert len(ids) == 1, results
    assert statuses.count(202) == 1 and statuses.count(200) == 4, statuses
    job_id = ids.pop()

    assert req("POST", "/api/v1/jobs", {**body, "brief": "beda"}, headers={"idempotency-key": key})[0] == 409
    assert req("GET", f"/api/v1/jobs/{job_id}", tenant="globex")[0] == 404

    deadline = time.time() + 90
    job = None
    while time.time() < deadline:
        status, job, _ = req("GET", f"/api/v1/jobs/{job_id}")
        assert status == 200
        if job["status"] in ("succeeded", "failed", "blocked"):
            break
        time.sleep(2)
    assert job and job["status"] == "succeeded", job
    assert job["workflow_instance_id"] == job_id
    assert job["attempts"] == 1
    assert job["result"]["artifact"]["provider"] == "mock-video"
    usage = d1(f"SELECT COUNT(*) AS n, SUM(cost_usd) AS c FROM usage_ledger WHERE job_id = '{job_id}'")
    assert usage[0]["n"] == 1 and usage[0]["c"] == 0


def test_no_paid_cost_recorded_anywhere():
    rows = d1("SELECT COALESCE(SUM(cost_usd), 0) AS c, COUNT(DISTINCT provider_id) AS p FROM usage_ledger WHERE provider_id NOT LIKE 'mock-%'")
    assert rows[0]["c"] == 0 and rows[0]["p"] == 0
