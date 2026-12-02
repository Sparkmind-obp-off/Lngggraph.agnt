-- ORVETHEN initial schema (D1 / SQLite). Every business row is tenant-scoped.
-- LangGraph checkpoint tables (checkpoints, writes) are owned and created by
-- langgraph-checkpoint-cloudflare-d1's WorkerCloudflareD1Saver.setup().

CREATE TABLE IF NOT EXISTS jobs (
  id               TEXT PRIMARY KEY,
  tenant_id        TEXT NOT NULL,
  idempotency_key  TEXT NOT NULL,
  request_hash     TEXT NOT NULL,
  capability       TEXT NOT NULL,
  brief            TEXT NOT NULL,
  status           TEXT NOT NULL CHECK (status IN ('queued','running','succeeded','failed','blocked','rejected','cancelled')),
  attempts         INTEGER NOT NULL DEFAULT 0,
  workflow_instance_id TEXT,
  result_json      TEXT,
  error            TEXT,
  artifact_key     TEXT,
  created_at       TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now')),
  updated_at       TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now')),
  UNIQUE (tenant_id, idempotency_key)
);
CREATE INDEX IF NOT EXISTS idx_jobs_tenant_created ON jobs (tenant_id, created_at);

CREATE TABLE IF NOT EXISTS usage_ledger (
  id          INTEGER PRIMARY KEY AUTOINCREMENT,
  tenant_id   TEXT NOT NULL,
  job_id      TEXT,
  provider_id TEXT NOT NULL,
  cost_usd    REAL NOT NULL DEFAULT 0 CHECK (cost_usd >= 0),
  created_at  TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now'))
);
CREATE INDEX IF NOT EXISTS idx_usage_tenant ON usage_ledger (tenant_id, created_at);

CREATE TABLE IF NOT EXISTS audit_events (
  id          INTEGER PRIMARY KEY AUTOINCREMENT,
  tenant_id   TEXT NOT NULL,
  request_id  TEXT NOT NULL,
  actor       TEXT NOT NULL,
  action      TEXT NOT NULL,
  target      TEXT,
  decision    TEXT NOT NULL,
  detail_json TEXT,
  created_at  TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now'))
);
CREATE INDEX IF NOT EXISTS idx_audit_tenant ON audit_events (tenant_id, created_at);
