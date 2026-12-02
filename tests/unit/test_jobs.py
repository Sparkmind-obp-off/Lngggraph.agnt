"""M4/M5: tenant-scoped jobs with idempotency, status transitions, audit."""

import pytest

from persistence.jobs import IdempotencyConflict, JobRepository


async def test_idempotent_create_and_replay(db):
    repo = JobRepository(db)
    job, created = await repo.create_or_get("t1", "key-00000001", "image", "brief", job_id="j1")
    assert created and job["status"] == "queued"
    again, created2 = await repo.create_or_get("t1", "key-00000001", "image", "brief", job_id="j2")
    assert not created2 and again["id"] == "j1"


async def test_same_key_different_payload_conflicts(db):
    repo = JobRepository(db)
    await repo.create_or_get("t1", "key-00000001", "image", "brief", job_id="j1")
    with pytest.raises(IdempotencyConflict):
        await repo.create_or_get("t1", "key-00000001", "image", "OTHER", job_id="j2")


async def test_keys_are_tenant_scoped(db):
    repo = JobRepository(db)
    a, _ = await repo.create_or_get("t1", "key-00000001", "image", "b", job_id="j1")
    b, created = await repo.create_or_get("t2", "key-00000001", "image", "b", job_id="j2")
    assert created and a["id"] != b["id"]
    assert await repo.get("t2", "j1") is None
    assert (await repo.get("t1", "j1"))["id"] == "j1"


async def test_lifecycle_retries_and_terminal_state(db):
    repo = JobRepository(db)
    await repo.create_or_get("t1", "key-00000001", "image", "b", job_id="j1")
    assert await repo.mark_running("t1", "j1")
    assert await repo.mark_running("t1", "j1")  # workflow retry => attempt 2
    assert await repo.finish("t1", "j1", "succeeded", result={"ok": True}, artifact_key="k")
    job = await repo.get("t1", "j1")
    assert job["attempts"] == 2 and job["status"] == "succeeded" and job["result"] == {"ok": True}
    # terminal states are immutable (replayed workflow step cannot regress)
    assert not await repo.mark_running("t1", "j1")
    assert not await repo.finish("t1", "j1", "failed", error="late")
    assert (await repo.get("t1", "j1"))["status"] == "succeeded"


async def test_audit_and_usage_rows_are_written(db):
    repo = JobRepository(db)
    await repo.audit("t1", "r1", "u1", "job.create", "j1", "allowed", {"authorization": "Bearer SECRET", "x": 1})
    await repo.record_usage("t1", "j1", "mock-image", 0.0)
    rows = await db.all("SELECT detail_json FROM audit_events")
    assert "SECRET" not in rows[0]["detail_json"]
    assert (await db.all("SELECT SUM(cost_usd) AS c FROM usage_ledger"))[0]["c"] == 0.0
