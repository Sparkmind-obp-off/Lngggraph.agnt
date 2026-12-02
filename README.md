# ORVETHEN Python Agentic Runtime

Fondasi runtime agentic berbasis **Python + LangGraph + LangChain** di **Cloudflare Python Workers**, dengan D1 (metadata + checkpoint) dan Cloudflare Workflows (durable jobs). Provider generation sungguhan **OFF** — hanya deterministic mock.

## Keputusan terkunci
- Python bahasa utama; LangGraph satu-satunya agent brain; LangChain hanya komponen di dalam node.
- Cloudflare Python Workers = runtime API; Workflows = lifecycle job (bukan reasoning).
- D1 = jobs, checkpoints, audit, usage ledger. R2 = artifacts (belum diimplementasi).
- Rp0-first, tanpa VPS / GitHub Actions / CI/CD / auto-deploy.

## Status (2026-12-02)
**M0–M6 diimplementasikan dan diuji LOKAL. BELUM DEPLOY.** Detail bukti: [`docs/IMPLEMENTATION_LOG.md`](docs/IMPLEMENTATION_LOG.md).

| Komponen | Status |
|---|---|
| Python Worker + `/health` (workerd/Pyodide lokal) | ✅ terverifikasi |
| LangGraph `ainvoke`: `validate_input → plan → policy_check → route_mock → evaluate → complete` | ✅ terverifikasi di Worker |
| LangChain (ChatPromptTemplate, BaseChatModel fake, StructuredTool) di node | ✅ terverifikasi di Pyodide |
| D1 checkpointer (`WorkerCloudflareD1Saver`) persist/resume + isolasi tenant | ✅ terverifikasi (D1 lokal) |
| Workflows (`JobWorkflow`) + idempotency konkuren | ✅ terverifikasi (Workflows lokal) |
| Auth HMAC bearer, tenant dari token, kill switch, cost guard | ✅ terverifikasi |
| R2 artifacts, `wait_for_event`, cancellation, callback auth | ❌ belum |
| Deploy ke Cloudflare | ❌ belum (butuh approval eksplisit) |

Temuan penting: `ormsgpack` (dependensi wajib `langgraph-checkpoint`) tidak punya wheel Pyodide. Diatasi dengan shim `src/compat/ormsgpack_shim.py` yang **byte-identical** dengan ormsgpack asli (diuji).

## API
| Method | Path | Auth | Keterangan |
|---|---|---|---|
| GET | `/health` | publik | status runtime + flag keamanan |
| POST | `/api/v1/agent/run` | Bearer | body `{"brief","capability":"image|video|audio|text","thread_id"?}` → jalankan graph sinkron |
| POST | `/api/v1/jobs` | Bearer + `Idempotency-Key` | buat job durable (202 baru / 200 replay / 409 payload beda) |
| GET | `/api/v1/jobs/{id}` | Bearer | status job (hanya tenant pemilik) |

Tenant **selalu** diambil dari token terverifikasi, bukan dari body.

## Struktur
```text
src/entrypoint.py          # Default (WorkerEntrypoint) + JobWorkflow (WorkflowEntrypoint)
src/compat/                # ormsgpack shim untuk Pyodide
src/graph/                 # state, builder (LangGraph), components (LangChain)
src/policy/guard.py        # kill switch, cost guard, blok provider real
src/providers/             # registry + mock tool deterministik
src/persistence/           # D1 wrapper, JobRepository (idempotency, audit, usage)
src/workflows/runner.py    # langkah job idempotent
src/services/              # config fail-closed, auth, HTTP app
migrations/0001_initial_schema.sql
tests/unit/                # CPython (71 test)
tests/worker/              # runtime Worker asli (7 test)
```

## Menjalankan lokal
Prasyarat: `uv`, Node 22.
```bash
uv sync                               # deps CPython (Python 3.14)
npm install                           # wrangler 4.170.0 (dipin)
uv run pytest -q tests/unit           # unit test CPython
cp .dev.vars.example .dev.vars        # isi AUTH_SIGNING_KEY acak >=32 char (jangan commit)
bash scripts/run_worker_tests.sh      # sync + migrasi D1 lokal + pywrangler dev + test Worker
```

## Data model (D1)
`jobs` (tenant_id, idempotency_key UNIQUE per tenant, status, attempts, workflow_instance_id, result_json, artifact_key), `usage_ledger`, `audit_events` (detail diredaksi), serta `checkpoints`/`writes` milik checkpointer LangGraph.

## Deploy
Belum dilakukan. Ikuti [`docs/CLOUDFLARE_BYOK_DEPLOYMENT.md`](docs/CLOUDFLARE_BYOK_DEPLOYMENT.md) setelah approval eksplisit. `wrangler.jsonc` memakai D1 id placeholder.

## Dokumen
[Master System Prompt](docs/MASTER_SYSTEM_PROMPT.md) · [Architecture](docs/ARCHITECTURE_VALIDATION_V1.md) · [Roadmap](docs/IMPLEMENTATION_ROADMAP.md) · [Build Prompt](docs/GENSPARK_MASTER_BUILD_PROMPT.md) · [BYOK Deploy](docs/CLOUDFLARE_BYOK_DEPLOYMENT.md) · [Checklist](docs/TESTING_AND_PRODUCTION_CHECKLIST.md) · [Implementation Log](docs/IMPLEMENTATION_LOG.md)
