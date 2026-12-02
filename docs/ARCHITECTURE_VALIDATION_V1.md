# ORVETHEN Architecture Validation v1

**Status:** Design baseline; implementation and runtime compatibility are not yet verified.  
**Date:** 2026-12-02  
**Repository:** Sparkmind-obp-off/Lngggraph.agnt

## 1. Locked decisions

| Area | Decision |
|---|---|
| Agent foundation | Hybrid: LangGraph + Cloudflare-native infrastructure |
| Agent graph core | LangGraph.js |
| Hosting target | Cloudflare Workers |
| Durable job orchestration | Cloudflare Workflows |
| Relational persistence | Cloudflare D1 |
| Binary assets | Cloudflare R2 |
| Stateful coordination | Durable Objects only where justified |
| External model providers | Disabled; mock adapters only initially |
| Deployment | Manual Wrangler; no GitHub Actions / CI-CD |
| Cost policy | Rp0-first; no paid resource or billing activation without owner approval |

LangGraph remains the primary agent graph and decision engine. Workflows own long-running job lifecycle, retries, waits, and resumptions. Do not implement two competing agent loops.

## 2. Target topology

~~~text
ORVETHEN Studio / Client
        |
Cloudflare Worker API Gateway
        |
        +----> LangGraph.js graph runtime (core)
        |        - planner
        |        - policy evaluator
        |        - provider router
        |        - result evaluator
        |
        +----> Cloudflare Workflows
        |        - durable media job lifecycle
        |        - bounded retries and waits
        |        - callback / approval resume
        |
        +----> D1: application records, checkpoints, usage ledger
        +----> R2: media and generated artifacts
        +----> Durable Objects: optional session coordination
        |
Provider Adapter Interface (mock-only initially)
~~~

## 3. Runtime compatibility rules

Target JavaScript/TypeScript first. Do not assume a package working in Node.js automatically works in Workers.

Before selecting dependencies, verify:
- package ESM compatibility and supported exports;
- use of Node built-ins, filesystem, child processes, native modules, TCP sockets, or unsupported globals;
- Worker bundle size and startup behavior;
- CPU and memory behavior under Workers limits;
- streaming behavior and request cancellation;
- compatibility date and nodejs_compat setting required by chosen versions.

Do not use standard PostgreSQL/Redis TCP checkpointers directly inside Workers. Do not introduce a VPS or external database as an implicit workaround.

### LangGraph.js persistence decision

Preferred target: a D1-backed LangGraph checkpointer implementing the official BaseCheckpointSaver contract. Treat this as custom engineering until proven by integration tests. Do not assume an unofficial/community D1 package is production-ready without auditing maintenance, API compatibility, license, and tests.

Required behavior:
- put
- putWrites
- getTuple
- list
- thread isolation by tenant and thread ID;
- deterministic ordering and pagination;
- safe serialization/versioning;
- transactional writes where required;
- checkpoint deletion/retention;
- recovery after Worker restart;
- migration tests.

Do not store image/video/audio binaries in D1 checkpoints. Store R2 object keys and small metadata only.

If a correct D1 checkpointer cannot be proven within free-tier constraints, stop and report the blocker. Do not silently switch to paid storage or VPS.

## 4. Separation of responsibilities

### LangGraph.js
Owns agent reasoning and graph control: parse brief, plan steps, evaluate policy/approval, select provider adapter, interpret results, and decide retry/fallback/iteration/completion.

### Cloudflare Workflows
Owns durable execution: job lifecycle, waiting for asynchronous callbacks, bounded retries, timeout handling, approval pauses, and idempotent finalization.

A Workflow should call graph steps at explicit boundaries. Do not keep one graph invocation alive while waiting for a provider for hours.

### D1
Owns tenants, users, projects, graph thread metadata/checkpoints, job metadata, provider registry metadata, usage ledger, audit events, and idempotency keys.

### R2
Owns image, video, audio, thumbnails, and other large artifacts. D1 stores object references and metadata, not large binaries.

### Durable Objects
Use only if a requirement needs strongly consistent per-session coordination, websocket/session ownership, or isolated mutable state. Do not duplicate all D1 data into Durable Objects.

## 5. Initial data model (proposal)

Use versioned migrations and document all schema changes.

- tenants(id, name, created_at)
- users(id, tenant_id, external_subject, role, created_at)
- projects(id, tenant_id, name, status, created_at, updated_at)
- agent_threads(id, tenant_id, project_id, graph_version, status, created_at, updated_at)
- graph_checkpoints(thread_id, checkpoint_id, parent_checkpoint_id, checkpoint_ns, checkpoint_json, metadata_json, created_at)
- graph_checkpoint_writes(thread_id, checkpoint_id, task_id, idx, channel, value_json, created_at)
- jobs(id, tenant_id, project_id, thread_id, workflow_instance_id, kind, status, idempotency_key, input_json, output_json, error_code, created_at, updated_at)
- provider_adapters(id, provider_key, capability, enabled, mode, policy_json, updated_at)
- usage_ledger(id, tenant_id, job_id, service, operation, units, estimated_cost, currency, created_at)
- audit_events(id, tenant_id, actor_id, action, resource_type, resource_id, details_json, created_at)

This is a proposal, not permission to apply a production migration. Review indexes, uniqueness, foreign keys, and D1 limits before implementation.

## 6. Provider adapter contract

All providers implement one internal interface. Initial implementations are deterministic mocks only.

Conceptual methods:
- capabilities()
- validate(input)
- estimate(input) — mock estimate only initially; never invent provider pricing.
- submit(input, idempotencyKey)
- getStatus(providerJobId)
- getResult(providerJobId)
- cancel(providerJobId), when supported.

Every adapter declares provider name/API version, supported modalities, auth secret names (never values), pricing verification date/source, commercial-use/license state, free-tier/quota state, async behavior, webhook verification, retryability/idempotency guarantees, and enabled/disabled state.

Real provider calls remain disabled until the owner explicitly approves the provider, use case, spending limit, and credential configuration.

## 7. Free-tier and cost-control policy

Cloudflare Free quotas and pricing can change. At implementation time, re-check official Cloudflare pricing/limits for Workers, Workflows, D1, R2, Queues, and Durable Objects. Record source URLs, date checked, and exact account plan. Do not copy historical quotas as guaranteed current entitlements.

Internal conservative test guardrails (not Cloudflare quotas):
- Workflow steps: target <=100/day during validation;
- concurrent jobs: 2 initially;
- graph nodes per job: <=8 initially;
- real provider requests: 0;
- paid API calls: 0;
- automatic paid fallback: disabled;
- auto top-up / auto-reload: disabled;
- billing upgrades: forbidden without approval.

Fail closed when a quota, budget, or usage measurement is unknown. Avoid unbounded loops/retries. Set explicit maximum graph iterations, workflow retries, job duration, payload sizes, and retention.

## 8. Security and governance

- Keep provider/API secrets in Cloudflare Worker Secrets, never source code, client bundles, D1, logs, or checkpoints.
- Never ask the owner to paste secrets into chat or commit them.
- Authenticate every API request and enforce tenant ownership at every database boundary.
- Validate and limit user input, uploads, callback payloads, and webhook signatures.
- Redact secrets and sensitive prompt material from logs.
- Apply role-based access and explicit owner approval for high-impact actions.
- No production DB migration, billing change, provider activation, public deployment, or irreversible operation without explicit owner approval.
- No automatic GitHub Actions or CI/CD workflow.

## 9. Test and validation matrix

### Runtime
- Worker builds with pinned dependencies.
- LangGraph graph compiles and runs in Workers.
- streaming and async invocation behavior verified.
- no unsupported Node API or TCP dependency is used.

### Persistence
- checkpoint put/get/list/write operations pass.
- thread and tenant isolation pass.
- Worker restart/recovery test passes.
- checkpoint schema migration and serialization versioning pass.
- concurrent writes do not corrupt checkpoints.

### Workflow
- successful mock job completes.
- transient error retries only within configured bound.
- permanent error terminates safely.
- callback is authenticated and idempotent.
- approval pause/resume works.
- duplicate requests do not duplicate side effects.

### Security and cost
- unauthenticated requests are rejected.
- cross-tenant reads/writes are rejected.
- secrets do not appear in responses or logs.
- provider mock is the only active adapter.
- spend guard rejects unknown or over-limit actions.
- no paid resource is created or invoked.

## 10. Acceptance gates

Do not mark v1 validated until:
1. Worker build succeeds using pinned, audited dependencies.
2. LangGraph.js runs on Workers without unsupported runtime dependencies.
3. D1 checkpointer passes persistence and recovery matrix.
4. Workflows orchestrate mock jobs with bounded retries and idempotency.
5. Tenant isolation and secret-handling tests pass.
6. Cost guard proves zero external paid calls.
7. Current Cloudflare Free limits are checked against official docs.
8. Deployment remains manual and owner-approved.

## 11. Official references to verify during implementation

- Workers: https://developers.cloudflare.com/workers/
- Workers limits: https://developers.cloudflare.com/workers/platform/limits/
- Workflows: https://developers.cloudflare.com/workflows/
- Workflows limits: https://developers.cloudflare.com/workflows/platform/limits/
- D1: https://developers.cloudflare.com/d1/
- D1 limits: https://developers.cloudflare.com/d1/platform/limits/
- R2 pricing: https://developers.cloudflare.com/r2/pricing/
- Durable Objects: https://developers.cloudflare.com/durable-objects/
- Cloudflare Agents: https://developers.cloudflare.com/agents/
- LangGraph.js: https://github.com/langchain-ai/langgraphjs
- LangGraph persistence: https://docs.langchain.com/oss/javascript/langgraph/persistence

**Truthfulness rule:** this is an architecture/validation specification, not evidence that runtime compatibility, quotas, tests, deployment, or production readiness have already been verified.
