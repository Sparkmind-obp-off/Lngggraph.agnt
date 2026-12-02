"""Workflow step logic: retry/replay safety and recovery."""

from persistence.jobs import JobRepository
from services.config import Settings
from workflows.runner import execute_job

S = Settings(kill_switch=False, real_providers_enabled=False, max_cost_usd_per_job=0.0, signing_key="k" * 32)


async def _job(db, brief="Poster", capability="image"):
    repo = JobRepository(db)
    await repo.create_or_get("t1", "key-00000001", capability, brief, job_id="j1")
    return repo


async def test_execute_job_success_writes_result_usage_and_audit(db):
    repo = await _job(db)
    out = await execute_job(repo, S, "t1", "j1")
    assert out["status"] == "succeeded"
    job = await repo.get("t1", "j1")
    assert job["status"] == "succeeded" and job["artifact_key"].startswith("t1/j1/")
    assert (await db.all("SELECT COUNT(*) AS n FROM usage_ledger"))[0]["n"] == 1


async def test_replay_after_completion_is_noop(db):
    repo = await _job(db)
    await execute_job(repo, S, "t1", "j1")
    again = await execute_job(repo, S, "t1", "j1")
    assert again == {"status": "succeeded", "replayed": True}
    assert (await db.all("SELECT COUNT(*) AS n FROM usage_ledger"))[0]["n"] == 1


async def test_recovery_after_crash_mid_run(db):
    repo = await _job(db)
    await repo.mark_running("t1", "j1")  # simulated crash after this step
    out = await execute_job(repo, S, "t1", "j1")
    assert out["status"] == "succeeded" and (await repo.get("t1", "j1"))["attempts"] == 2


async def test_blocked_job_is_terminal(db):
    repo = await _job(db)
    s = Settings(kill_switch=True, real_providers_enabled=False, max_cost_usd_per_job=0.0, signing_key="k" * 32)
    out = await execute_job(repo, s, "t1", "j1")
    assert out["status"] == "blocked" and (await repo.get("t1", "j1"))["status"] == "blocked"


async def test_missing_or_foreign_job(db):
    repo = await _job(db)
    assert (await execute_job(repo, S, "t2", "j1"))["status"] == "not_found"
