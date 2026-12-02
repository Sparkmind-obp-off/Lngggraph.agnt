"""Tenant-scoped job repository with idempotency and guarded transitions."""

from __future__ import annotations

import hashlib
import json
from typing import Any

TERMINAL = ("succeeded", "failed", "blocked", "rejected", "cancelled")
_REDACT_KEYS = {"authorization", "token", "secret", "password", "api_key", "apikey", "cookie"}


class IdempotencyConflict(Exception):
    """Same (tenant, idempotency key) reused with a different payload."""


def request_hash(capability: str, brief: str) -> str:
    return hashlib.sha256(json.dumps([capability, brief], ensure_ascii=False).encode()).hexdigest()


def redact(detail: Any) -> Any:
    if isinstance(detail, dict):
        return {k: ("[REDACTED]" if str(k).lower() in _REDACT_KEYS else redact(v)) for k, v in detail.items()}
    if isinstance(detail, list):
        return [redact(v) for v in detail]
    return detail


def _row_to_job(row: dict | None) -> dict | None:
    if row is None:
        return None
    job = dict(row)
    job["result"] = json.loads(job.pop("result_json")) if job.get("result_json") else None
    job.pop("request_hash", None)
    return job


class JobRepository:
    def __init__(self, db: Any) -> None:
        self.db = db

    async def get(self, tenant_id: str, job_id: str) -> dict | None:
        rows = await self.db.all("SELECT * FROM jobs WHERE tenant_id = ? AND id = ?", (tenant_id, job_id))
        return _row_to_job(rows[0] if rows else None)

    async def create_or_get(self, tenant_id: str, idem_key: str, capability: str, brief: str, *, job_id: str) -> tuple[dict, bool]:
        """Insert atomically; on (tenant, key) collision return the existing job.

        ``INSERT ... ON CONFLICT DO NOTHING`` makes concurrent duplicates safe:
        exactly one insert wins and every caller reads back the same row.
        """
        rh = request_hash(capability, brief)
        changes = await self.db.run(
            "INSERT INTO jobs (id, tenant_id, idempotency_key, request_hash, capability, brief, status) "
            "VALUES (?, ?, ?, ?, ?, ?, 'queued') ON CONFLICT (tenant_id, idempotency_key) DO NOTHING",
            (job_id, tenant_id, idem_key, rh, capability, brief),
        )
        rows = await self.db.all(
            "SELECT * FROM jobs WHERE tenant_id = ? AND idempotency_key = ?", (tenant_id, idem_key)
        )
        row = rows[0]
        if row["request_hash"] != rh:
            raise IdempotencyConflict(idem_key)
        return _row_to_job(row), bool(changes) and row["id"] == job_id

    async def attach_workflow(self, tenant_id: str, job_id: str, instance_id: str) -> None:
        await self.db.run(
            "UPDATE jobs SET workflow_instance_id = ?, updated_at = strftime('%Y-%m-%dT%H:%M:%fZ','now') WHERE tenant_id = ? AND id = ?",
            (instance_id, tenant_id, job_id),
        )

    async def mark_running(self, tenant_id: str, job_id: str) -> bool:
        changes = await self.db.run(
            "UPDATE jobs SET status = 'running', attempts = attempts + 1, updated_at = strftime('%Y-%m-%dT%H:%M:%fZ','now') "
            "WHERE tenant_id = ? AND id = ? AND status IN ('queued','running')",
            (tenant_id, job_id),
        )
        return changes > 0

    async def finish(self, tenant_id: str, job_id: str, status: str, *, result: dict | None = None, error: str | None = None, artifact_key: str | None = None) -> bool:
        if status not in TERMINAL:
            raise ValueError(status)
        changes = await self.db.run(
            "UPDATE jobs SET status = ?, result_json = ?, error = ?, artifact_key = ?, updated_at = strftime('%Y-%m-%dT%H:%M:%fZ','now') "
            "WHERE tenant_id = ? AND id = ? AND status IN ('queued','running')",
            (status, json.dumps(result) if result is not None else None, error, artifact_key, tenant_id, job_id),
        )
        return changes > 0

    async def audit(self, tenant_id: str, request_id: str, actor: str, action: str, target: str | None, decision: str, detail: dict | None = None) -> None:
        await self.db.run(
            "INSERT INTO audit_events (tenant_id, request_id, actor, action, target, decision, detail_json) VALUES (?, ?, ?, ?, ?, ?, ?)",
            (tenant_id, request_id, actor, action, target, decision, json.dumps(redact(detail or {}))),
        )

    async def record_usage(self, tenant_id: str, job_id: str | None, provider_id: str, cost_usd: float) -> None:
        await self.db.run(
            "INSERT INTO usage_ledger (tenant_id, job_id, provider_id, cost_usd) VALUES (?, ?, ?, ?)",
            (tenant_id, job_id, provider_id, float(cost_usd)),
        )
