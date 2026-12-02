# ORVETHEN Architecture Validation v2 — Python-first

**Status:** Architecture decisions locked; implementation/runtime compatibility NOT YET VERIFIED.  
**Date:** 2026-12-02

## 1. Executive decision
Primary path: **Python + LangGraph + LangChain on Cloudflare Python Workers**.

Priority: Python; LangGraph as the only agent brain; LangChain as supporting components; Python Workers as API runtime; Workflows for durable job lifecycle (Python integration must be proven); D1 for relational state/checkpoints; R2 for binary artifacts; Durable Objects optional.

LangGraph owns graph state, control flow, routing, and decisions. LangChain provides components invoked inside graph nodes. No second agent loop, parallel JS/TS app, or default VPS.

## 2. Locked architecture
| Layer | Decision |
|---|---|
| Language | Python |
| Runtime | Cloudflare Python Workers |
| Agent brain | LangGraph only |
| Supporting framework | LangChain |
| Durable jobs | Cloudflare Workflows, subject to proof |
| Relational persistence | D1 |
| Binary artifacts | R2 |
| Optional coordination | Durable Objects |
| Providers | deterministic mocks only |
| Deploy | manual, owner-approved |
| CI/CD | none; no GitHub Actions |
| Cost | Rp0-first; explicit approval before paid action |

## 3. Topology
```text
Client / Studio
  -> Cloudflare Python Worker
      -> LangGraph (validate -> plan -> policy -> route -> evaluate -> complete)
          -> LangChain components (models/tools/retrievers/prompts)
      -> Cloudflare Workflows (durable jobs, wait/retry/resume)
      -> D1 (metadata/jobs/checkpoints/audit/usage)
      -> R2 (media/artifacts)
      -> Durable Objects (optional coordination)
Provider adapters: deterministic mocks only; real generation OFF
```

## 4. Python Workers constraints
Official references:
- https://developers.cloudflare.com/workers/languages/python/
- https://github.com/cloudflare/workers-py
- https://github.com/cloudflare/python-workers-examples

Verify current CLI/template and `uv`/`pywrangler` commands before use. Python Workers are Pyodide-based: audit dependencies for native extensions, subprocess, threads, sockets, filesystem assumptions, serialization, and CPython-only behavior. Pin versions and test inside the actual local Worker runtime. CPython tests alone are insufficient. Keep handlers async and bounded; do not add FastAPI without proof of compatibility and need.

## 5. LangGraph and LangChain
LangGraph owns graph state, nodes/edges, conditional routing, planning, policy gates, bounded loops, checkpoint continuity, and evaluation.

Initial deterministic graph:
`validate_input -> plan -> policy_check -> route_mock -> evaluate -> complete`.

Use async Worker calls only: `await graph.ainvoke(...)` and `await graph.astream(...)`. Avoid sync `invoke`/`stream` in Worker paths because synchronous Pregel may depend on ThreadPoolExecutor/OS threads not supported as normal Worker execution.

LangChain is only a component layer used inside graph nodes: model abstractions, tools, retrievers, prompts, structured output, and audited integrations. No LangChain agent executor/competing loop. Begin with fakes/mocks; no external inference.

## 6. D1 checkpointing
Candidate: https://github.com/cloudflare/langchain-cloudflare/tree/main/libs/langgraph-checkpoint-cloudflare-d1  
Package candidate: `langgraph-checkpoint-cloudflare-d1[worker]`; adapter candidate: `WorkerCloudflareD1Saver`.

Audit current package version, imports, API, schema, license, tests, and Pyodide compatibility before use. Prove checkpoint put/get/list/write, serialization, tenant/thread isolation, concurrency, and restart recovery. If incompatible, mark blocked with evidence. Do not fake persistence, use paid Postgres/Redis, or require VPS.

## 7. Workflows
Workflows owns durable job lifecycle, not agent reasoning. Lifecycle: accepted -> planned -> queued -> running -> waiting -> resumed -> succeeded/failed/cancelled. Each job needs tenant scope, stable ID, idempotency key, bounded retries/timeouts, persisted progress, terminal states, and authenticated callbacks.

Prove Python integration from current official docs and actual local runtime tests. If a bridge is necessary, document trade-offs and obtain approval before materially changing the Python-first architecture. No parallel JS agent brain.

## 8. Data and provider boundaries
D1: tenant/user/project/thread/job/checkpoint/provider metadata/usage/audit/idempotency. R2: media and large artifacts; D1 stores keys and metadata, not large binary payloads. DO only for demonstrated coordination needs.

Provider adapter contract should expose capabilities, validation, cost estimate source/date, submit/status/result/cancel, quota/license evidence, async behavior, idempotency, and enabled state. Real providers default OFF. An open-source SDK does not mean hosted inference is free.

## 9. Security and cost
- Rp0-first. No paid resources, billing activation, plan upgrades, top-up, auto-reload, subscriptions, or paid API calls without explicit owner approval.
- Verify current Cloudflare pricing/limits and provider pricing/quotas from official sources; record dates.
- Fail closed on unknown cost, quota, license, compatibility, or permission.
- No VPS, CI/CD, GitHub Actions, automatic deployment, or hidden network calls.
- Secrets only in private environment/Worker Secrets; never commit/log/store in D1/R2/checkpoints/client bundles.
- Authenticate requests, enforce tenant membership, parameterize SQL, validate payloads, verify callbacks, redact logs.
- No production migration/resource mutation/public deploy without action-specific approval.

## 10. Initial data model (proposal only)
tenants, users, projects, agent_threads, jobs, provider_adapters, usage_ledger, audit_events. The selected checkpointer may own additional schema. Adapt only after source/API audit. This proposal is not authorization for production migration.

## 11. Acceptance gates
Do not claim validated until Python Worker builds/runs; LangGraph async execution passes in Worker; LangChain components pass Pyodide tests; D1 checkpoint passes or blocker is recorded; Workflows Python integration is proven; mock jobs pass idempotency/retry/recovery; tenant/security tests pass; cost guard proves zero paid calls; current limits are checked; deployment remains manual and owner-approved.

## References
- Python Workers: https://developers.cloudflare.com/workers/languages/python/
- Workers limits: https://developers.cloudflare.com/workers/platform/limits/
- Workflows: https://developers.cloudflare.com/workflows/
- D1: https://developers.cloudflare.com/d1/
- R2 pricing: https://developers.cloudflare.com/r2/pricing/
- LangGraph: https://docs.langchain.com/oss/python/langgraph/overview
- LangChain: https://docs.langchain.com/oss/python/langchain/overview
- Cloudflare integrations: https://github.com/cloudflare/langchain-cloudflare

**Truthfulness:** This is an architecture specification, not proof of implementation, runtime compatibility, passing tests, or production readiness.
