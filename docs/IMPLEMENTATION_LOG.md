# Implementation Log — ORVETHEN Python Agentic Runtime

**Date:** 2026-12-02 · **Branch:** `main` · **Scope:** M0–M6 (local only). **M7 deploy: NOT performed.**

## 1. M0 — Audit findings

| Item | Found | Evidence | Action |
|---|---|---|---|
| Source code before this work | No (docs-only repo) | `git ls-files` = README + 6 docs | Bootstrapped Python Worker |
| Toolchain | uv 0.13.12, Node 22.23.5, wrangler 4.170.0, workers-py (pywrangler) 1.17.9 | `uv --version`, `npm view wrangler version` | Pinned |
| Python Workers runtime | Python 3.14 (Pyodide 314.x) selected by `compatibility_date >= 2026-09-08` | `pywrangler/metadata.py` | `compatibility_date = 2026-11-01` |
| **Blocker: `ormsgpack`** | `langgraph-checkpoint>=3.0.1` requires `ormsgpack>=1.12` (Rust); **no Pyodide/PyEmscripten wheel** on PyPI or index.pyodide.org (0.27.7, 0.28.3, 314.0.7) | first `pywrangler sync` failed: "ormsgpack>=1.12.0 has no usable wheels" | Resolved with byte-compatible shim (§3) |
| Other native deps | xxhash, msgpack, orjson, pydantic-core, uuid-utils, zstandard, websockets | `pylock.toml` pyemscripten wheels | All resolved natively — no stubs needed |
| Cloudflare upstream workaround | `langchain-cloudflare` example uses JSON-fallback ormsgpack stubs + manual wheel extraction | `libs/langgraph-checkpoint-cloudflare-d1/examples/workers/` | Not adopted (JSON fallback is not wire-compatible) |
| D1 checkpointer | `langgraph-checkpoint-cloudflare-d1[worker]==0.1.6`, MIT, `WorkerCloudflareD1Saver` via `sqlalchemy-cloudflare-d1` | wheel source audited | Integrated |
| Python Workflows | Supported: `WorkflowEntrypoint`, `step.do(config=...)`, `python_workflows` flag | developers.cloudflare.com/workflows/python/ | Integrated (no JS bridge needed) |
| Thread usage in langchain-core | `BaseChatModel._agenerate`, `BaseOutputParser.aparse`, sync tools fall back to `run_in_executor` | source grep | Only native-async components used |

## 2. Dependency matrix (runtime, all MIT unless noted)

| Package | Version | License | Pyodide |
|---|---|---|---|
| langgraph | 1.2.25 | MIT | pure Python ✅ |
| langgraph-checkpoint | 4.3.2 | MIT | pure, needs ormsgpack → shim ✅ |
| langchain-core | 1.8.5 | MIT | pure ✅ |
| langgraph-checkpoint-cloudflare-d1[worker] | 0.1.6 | MIT | pure ✅ |
| sqlalchemy-cloudflare-d1 | 0.4.1 | MIT | pure ✅ |
| msgpack | 1.1.2 | Apache-2.0 | pyemscripten wheel ✅ |
| xxhash / uuid-utils / pydantic-core / orjson | 4.1.0 / 0.20.0 / 2.50.5 / 3.11.8 | BSD-2 / BSD-3 / MIT / MIT-or-Apache-2.0 | pyemscripten wheels ✅ |

Full Worker lock: `pylock.toml`; CPython lock: `uv.lock`.

## 3. ormsgpack shim (`src/compat/ormsgpack_shim.py`)
* Registered by `compat.install_runtime_shims()` **only if** real `ormsgpack` is not importable (CPython keeps native).
* Produces **byte-identical** MessagePack vs real ormsgpack 1.13.1 for LangGraph's option set (tested: 15 value types + JsonPlusSerializer messages/datetime/UUID/containers).
* Checkpoints are portable between CPython and the Worker.
* Risk: tracks ormsgpack semantics manually; re-run `tests/unit/test_ormsgpack_shim.py` on every langgraph-checkpoint upgrade.

## 4. Commands run and results

| Command | Result |
|---|---|
| `uv run pytest -q tests/unit` (CPython 3.14.10) | **71 passed** |
| `uv run pywrangler sync` | SUCCESS (40 packages, Pyodide 3.14) |
| `uv run pywrangler d1 migrations apply DB --local` | `0001_initial_schema.sql ✅` (local SQLite only) |
| `uv run pywrangler dev` + `uv run pytest -q tests/worker` | **7 passed** (actual workerd + Pyodide) |
| `uv run pywrangler deploy --dry-run --outdir /tmp/cfbuild` | Total Upload 32,394 KiB (limit 64 MiB uncompressed) — **no upload** |

## 5. Evidence matrix

| Integration | Status | Evidence |
|---|---|---|
| Python Worker startup + `/health` | ✅ VERIFIED (local workerd) | `test_health_runs_in_python_worker_with_shim` (`ormsgpack: "shim"` proves Pyodide) |
| LangGraph async (`ainvoke`) in Worker | ✅ VERIFIED | node order trace in Worker test |
| LangChain in nodes (ChatPromptTemplate, BaseChatModel, StructuredTool) | ✅ VERIFIED in Pyodide | plan + `mock://` artifact from Worker |
| D1 checkpointer put/get/writes + resume across invocations | ✅ VERIFIED (local D1) | second request on same thread has 12 trace entries; rows in `checkpoints`/`writes` |
| Checkpoint tenant isolation | ✅ VERIFIED | thread ids namespaced `tenant:thread`; globex sees fresh state |
| Workflows create → step → D1 update | ✅ VERIFIED (local Workflows) | job reaches `succeeded`, `workflow_instance_id == job_id`, `attempts == 1` |
| Idempotency under concurrency | ✅ VERIFIED | 5 parallel POSTs → 1×202, 4×200, one job id; payload change → 409 |
| Retry/replay/recovery safety | ✅ CPython unit tests | terminal states immutable; usage not double-written; crash-after-running recovers |
| Workflow `wait_for_event` / cancellation / callback auth | ❌ NOT IMPLEMENTED | next milestone |
| R2 artifacts | ❌ NOT IMPLEMENTED | only `artifact_key` metadata stored |
| Durable Objects | NOT USED | no proven need |
| Auth (HMAC bearer) + tenant from token | ✅ VERIFIED | body `tenant_id` ignored (unit + Worker) |
| Kill switch / cost guard / real providers OFF | ✅ VERIFIED | config fails closed; registry rejects enabled real providers |
| Zero paid calls | ✅ | no external network calls exist in code; usage ledger only `mock-*` at 0.0 |

## 6. Known risks / limitations
1. **Silent checkpoint write failure (upstream):** `WorkerCloudflareD1Saver._execute_query` returns `success=False` instead of raising, and `aput` logs but continues. A D1 outage would not fail the graph run. Mitigation candidate: wrapper saver that raises — owner decision.
2. **CPU limit:** Workers Free = 10 ms CPU/request. Python + LangGraph per-request CPU was **not measured**; it is likely above 10 ms → may require Workers Paid (USD 5/month). **Cost unknown → deployment blocked until owner decides.**
3. Auth is a self-contained HMAC token for the foundation; production should use the owner's IdP (e.g. Cloudflare Access JWT).
4. Bundle is 32 MB (vendored); startup relies on Python Workers snapshots — startup time not yet measured remotely.

## 7. Deployment status
**Not deployed.** No Cloudflare account, D1, Workflow, R2, DNS or secret was created or modified. `wrangler.jsonc` contains a placeholder D1 id (`0000…`).
