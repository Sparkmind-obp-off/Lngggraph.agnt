# ORVETHEN Architecture Validation v2 — Python-first

**Status:** Updated architecture decision; implementation and end-to-end runtime compatibility are NOT YET VERIFIED.  
**Date:** 2026-12-02  
**Repository:** Sparkmind-obp-off/Lngggraph.agnt

## 1. Executive decision

The primary implementation path is **Python + LangGraph + LangChain on Cloudflare Python Workers**.

Priority order:
1. **Python** — primary language and application runtime.
2. **LangGraph** — highest-priority and single agent orchestration/decision engine.
3. **LangChain** — supporting framework for model, tool, retriever, and integration components used by the graph.
4. **Cloudflare Workers / Python Workers** — hosting and API runtime.
5. **Cloudflare Workflows** — durable job lifecycle, retries, waits, and resume.
6. **D1 + R2** — structured persistence and binary artifacts.
7. **Durable Objects** — optional coordination primitive only when a demonstrated requirement exists.

LangChain and LangGraph are both intentionally included. They have distinct responsibilities: LangGraph owns graph state and control flow; LangChain supplies compatible model/tool/retriever integrations. Do not build a second agent loop in LangChain, a custom orchestration engine, or a parallel JS/TS implementation.

This decision replaces the previous JavaScript-first baseline. Existing JavaScript/TypeScript architecture assumptions must not silently remain in implementation instructions.

## 2. Locked decisions

| Area | Decision |
|---|---|
| Primary language | Python |
| Primary runtime | Cloudflare Python Workers |
| Agent graph / decision engine | LangGraph (highest priority; one graph brain) |
| Supporting AI framework | LangChain |
| Hosting / API entrypoint | Cloudflare Python Workers |
| Durable job lifecycle | Cloudflare Workflows, subject to Python integration validation |
| Structured persistence | Cloudflare D1 |
| LangGraph checkpointing | Evaluate Cloudflare's D1 checkpointer package and Python Worker adapter |
| Binary assets | Cloudflare R2 |
| Stateful coordination | Durable Objects only when justified |
| External model/media providers | Disabled initially; deterministic mocks only |
| Deployment | Manual; Python Workers CLI (pywrangler) |
| CI/CD | No GitHub Actions and no automatic deployment |
| Cost policy | Rp0-first; no paid resource, billing activation, or paid API call without explicit owner approval |
| Infrastructure | No VPS requirement; no external paid database/Redis requirement |

## 3. Target topology

~~~text
ORVETHEN Studio / Client
        |
Cloudflare Python Worker (API entrypoint)
        |
        +----> LangGraph (single agent brain)
        |        - parse brief / validate request
        |        - plan and decompose tasks
        |        - evaluate policy and approval
        |        - choose capability / provider adapter
        |        - evaluate result and decide next step
        |
        +----> LangChain integrations
        |        - model interfaces (mock first)
        |        - tools and retrievers
        |        - prompt / output utilities
        |
        +----> Cloudflare Workflows
        |        - durable job lifecycle
        |        - bounded retries and waits
        |        - callback / approval resume
        |
        +----> D1
        |        - application metadata
        |        - LangGraph checkpoints / writes
        |        - job state, audit, usage ledger
        |
        +----> R2
        |        - image / video / audio / artifacts
        |
        +----> Durable Objects (optional)
                 - per-session coordination when justified

Provider Adapter Interface (deterministic mocks only initially)
Real provider activation: OFF
~~~

## 4. Python Workers runtime requirements

Use Cloudflare's Python Workers runtime, not a conventional long-running Python server or a VPS.

Implementation must verify the current official documentation and pinned toolchain. Expected setup references include:
- Python Workers documentation: https://developers.cloudflare.com/workers/languages/python/
- Python Workers examples: https://github.com/cloudflare/python-workers-examples
- Python Workers CLI / pywrangler: https://github.com/cloudflare/workers-py
- Python Workers compatibility flag: `python_workers`
- Local development: `uv run pywrangler dev`
- Manual deployment command (only after explicit approval): `uv run pywrangler deploy`

The documented bootstrap flow may use `uvx --from workers-py pywrangler init`. Confirm the current CLI and project template before using it. Do not assume a command remains current without checking official docs.

Runtime constraints:
- Python Workers use a Pyodide-based runtime. Audit every dependency for compatibility; a package that works in CPython may fail in Pyodide.
- Do not assume native extensions, subprocesses, filesystem access, OS threads, arbitrary sockets, or CPython-specific behavior are available.
- Pin dependency versions and record evidence for each selected package.
- Use supported Worker bindings and FFI only where documented.
- Keep request handling async and bounded.
- Test cold start, request limits, CPU/memory behavior, serialization, and failure handling in the actual Worker runtime.
- Avoid adding a framework such as FastAPI unless its compatibility and value are demonstrated. A small Python Worker entrypoint is preferred initially.

## 5. LangGraph and LangChain responsibilities

### LangGraph — primary / highest priority

LangGraph owns:
- graph state and typed state schema;
- node and edge definitions;
- conditional routing;
- planning and task decomposition;
- policy and approval gates;
- bounded loops and iteration limits;
- graph-level retry/fallback decisions;
- checkpoint/thread continuity;
- evaluation and completion decisions.

The first graph should be deterministic and provider-independent:

`validate_input -> plan -> policy_check -> route_mock -> evaluate -> complete`

Do not make a real model call in the initial graph. Use deterministic nodes and test fixtures first.

### LangChain — supporting framework

Use LangChain where it provides concrete compatible components:
- chat/model abstractions;
- tool interfaces;
- retrievers and document loaders, if needed;
- prompt templates and structured output helpers;
- provider integrations that pass the cost, license, and runtime gates.

LangChain does not own a competing workflow loop, job lifecycle, or second orchestration graph. LangGraph calls the LangChain components from its nodes when needed.

### Model/provider activation

All actual model and media provider calls remain disabled until the owner explicitly approves the exact provider, capability, account, spending limit, and credential setup. Initial tests use fakes/mocks only. Do not mistake a free SDK or open-source package for a free hosted inference service.

## 6. LangGraph checkpointing with D1

Preferred candidate for validation:
- Project: https://github.com/cloudflare/langchain-cloudflare
- D1 checkpoint package: https://github.com/cloudflare/langchain-cloudflare/tree/main/libs/langgraph-checkpoint-cloudflare-d1
- Package: `langgraph-checkpoint-cloudflare-d1`
- Python Worker extra documented by the package: `langgraph-checkpoint-cloudflare-d1[worker]`
- Python Worker adapter documented as `WorkerCloudflareD1Saver`, using the D1 binding (for example `env.DB`) directly.

Important runtime rule: in Python Workers, use asynchronous graph methods such as `await graph.ainvoke(...)` and `await graph.astream(...)`. Do not use synchronous `graph.invoke(...)` or `graph.stream(...)` in the Worker path. The package documentation explains that LangGraph's synchronous Pregel execution uses `ThreadPoolExecutor`, which is not supported as a normal OS-thread execution model in the Workers/Pyodide runtime.

Treat package names, imports, APIs, and compatibility as version-sensitive. Before implementation:
1. inspect current source, releases, README, license, maintenance, and tests;
2. pin compatible versions of LangGraph, LangChain, and the D1 checkpoint package;
3. verify the Worker extra and actual import paths;
4. compile and run an integration test in the real local Python Worker runtime;
5. prove checkpoint put/get/list/write, tenant/thread isolation, restart recovery, and serialization behavior.

Do not assume that a successful CPython pytest run proves Worker compatibility.

If this package cannot be proven compatible, stop and document the exact blocker. Do not silently write a fake checkpointer, switch to paid Postgres/Redis, or introduce a VPS.

## 7. Cloudflare Workflows and durable job lifecycle

Workflows own the durable job lifecycle, not agent reasoning:
- accepted;
- planned;
- queued;
- running;
- waiting for callback / approval;
- resumed;
- succeeded / failed / cancelled.

LangGraph runs at explicit decision boundaries. Do not keep one graph invocation open while a media provider or human approval may take hours or days.

Python integration with Workflows must be validated against current Cloudflare documentation and actual runtime support. If a direct Python Workflow entrypoint is unavailable or limited, present the smallest Cloudflare-native bridge and its trade-offs before implementing it. Do not silently create a parallel JavaScript agent brain. A minimal JS bridge is not the default and requires owner approval if it materially changes the selected Python-first architecture.

Every job must have:
- stable job ID and tenant scope;
- idempotency key;
- bounded retries and timeout;
- explicit terminal states;
- persisted progress and error classification;
- approval pause/resume where applicable;
- duplicate-submission protection.

## 8. D1, R2, and Durable Objects

### D1
Owns relational records: tenants, users, projects, graph thread metadata/checkpoints, jobs, provider registry metadata, usage ledger, audit events, and idempotency keys.

Use versioned migrations. Review indexes, uniqueness, foreign keys, D1 SQL constraints, and concurrency behavior. No production migration is authorized by this specification.

### R2
Owns large binary artifacts: images, videos, audio, thumbnails, and generated files. D1 stores object keys, ownership, content type, size, checksum, and metadata—not large media bytes.

### Durable Objects
Optional. Use only for demonstrated needs such as strongly consistent per-session coordination, websocket ownership, or isolated mutable state. Do not duplicate all D1 records into Durable Objects.

## 9. Initial data model proposal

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

This is a design proposal only, not permission to apply production migrations. Adapt to the selected checkpointer package's actual schema requirements after source audit.

## 10. Provider adapter contract

All providers implement one internal interface. Initial implementations are deterministic mocks only.

Conceptual methods:
- `capabilities()`
- `validate(input)`
- `estimate(input)` — mock estimate only initially; never invent real provider pricing
- `submit(input, idempotency_key)`
- `get_status(provider_job_id)`
- `get_result(provider_job_id)`
- `cancel(provider_job_id)`, when supported

Each adapter declares:
- provider and API version;
- supported modalities;
- required secret names (never secret values);
- pricing verification date and source;
- commercial-use/license state;
- free-tier/quota state and verification date;
- async behavior and webhook verification;
- idempotency/retry guarantees;
- enabled/disabled state.

Real provider calls remain OFF until explicit owner approval.

## 11. Cost, limits, and safety

Cloudflare Free quotas and pricing can change. Re-check official Cloudflare pricing/limits at implementation time for Workers, Workflows, D1, R2, Queues, and Durable Objects. Record the account plan, source URLs, and date checked. Never state that a service is free merely because an SDK or framework is open source.

Internal conservative test guardrails (not Cloudflare service quotas):
- Workflow steps: target <=100/day during validation;
- concurrent jobs: 2 initially;
- graph nodes per job: <=8 initially;
- real provider requests: 0;
- paid API calls: 0;
- automatic paid fallback: disabled;
- auto top-up / auto-reload: disabled;
- billing upgrades: forbidden without approval.

Fail closed whenever cost, quota, or usage is unknown. Set explicit maximum graph iterations, workflow retries, job duration, payload sizes, and retention.

## 12. Security and governance

- Keep secrets in Cloudflare Worker Secrets; never source code, client bundles, D1, logs, checkpoints, or chat.
- Never ask the owner to paste secrets into chat or commit them.
- Authenticate API requests and enforce tenant ownership at every database boundary.
- Use parameterized SQL and validate all input.
- Limit uploads, callback payloads, and webhook requests; verify webhook signatures.
- Redact secrets and sensitive prompt material from logs.
- Apply role-based access and explicit owner approval for high-impact actions.
- No production DB migration, billing change, provider activation, public deployment, or irreversible operation without explicit owner approval.
- No GitHub Actions or CI/CD workflow.

## 13. Test and validation matrix

### Python and runtime
- dependencies are pinned and license-audited;
- project builds with pywrangler;
- Python Worker starts locally;
- LangGraph graph compiles in the Worker runtime;
- async `ainvoke` and `astream` are verified;
- sync invocation is absent from Worker execution paths;
- selected LangChain components import and run in Pyodide;
- no unsupported native extension, thread, subprocess, TCP, or filesystem assumption remains.

### Persistence
- D1 checkpoint put/get/list/write operations pass;
- tenant and thread isolation pass;
- serialization and versioning pass;
- concurrent writes are safe;
- Worker restart/recovery passes.

### Workflow
- mock job succeeds;
- transient failure retries only within configured bounds;
- permanent failure terminates safely;
- callback is authenticated and idempotent;
- approval pause/resume works;
- duplicate submissions do not duplicate side effects;
- Python/Workflow integration is demonstrated, not assumed.

### Security and cost
- unauthenticated requests are rejected;
- cross-tenant access is rejected;
- secrets do not appear in responses/logs;
- mock provider is the only active adapter;
- spend guard rejects unknown or over-limit actions;
- no paid resource or external generation call occurs.

## 14. Acceptance gates

Do not mark the architecture/runtime validated until:
1. Python Worker build succeeds with pinned, audited dependencies.
2. LangGraph runs in the actual Python Worker runtime using async APIs.
3. LangChain components used by the graph pass Pyodide compatibility tests.
4. D1 checkpoint adapter passes persistence, isolation, and recovery tests.
5. Cloudflare Workflows integration with the Python-first design is proven.
6. Mock jobs complete with bounded retries and idempotency.
7. Tenant isolation and secret-handling tests pass.
8. Cost guard proves zero external paid calls.
9. Current Cloudflare Free limits are checked against official docs and the actual account plan.
10. Deployment remains manual and owner-approved.

## 15. Official references

- Python Workers: https://developers.cloudflare.com/workers/languages/python/
- Python Workers examples: https://github.com/cloudflare/python-workers-examples
- workers-py / pywrangler: https://github.com/cloudflare/workers-py
- Workers limits: https://developers.cloudflare.com/workers/platform/limits/
- Workflows: https://developers.cloudflare.com/workflows/
- Workflows limits: https://developers.cloudflare.com/workflows/platform/limits/
- D1: https://developers.cloudflare.com/d1/
- D1 limits: https://developers.cloudflare.com/d1/platform/limits/
- R2 pricing: https://developers.cloudflare.com/r2/pricing/
- Durable Objects: https://developers.cloudflare.com/durable-objects/
- LangGraph Python: https://docs.langchain.com/oss/python/langgraph/overview
- LangChain Python: https://docs.langchain.com/oss/python/langchain/overview
- Cloudflare LangChain integrations: https://github.com/cloudflare/langchain-cloudflare
- Cloudflare D1 LangGraph checkpoint package: https://github.com/cloudflare/langchain-cloudflare/tree/main/libs/langgraph-checkpoint-cloudflare-d1

**Truthfulness rule:** This document records the chosen architecture and validation plan. It is not evidence that dependencies, runtime compatibility, quotas, tests, deployment, or production readiness have already been verified.
