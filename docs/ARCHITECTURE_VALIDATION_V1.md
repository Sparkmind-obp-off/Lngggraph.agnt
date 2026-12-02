# ORVETHEN Architecture Validation — Python-first

**Status:** Architecture decision approved as the target; implementation and end-to-end runtime compatibility remain unverified until tests pass.  
**Date:** 2026-12-02  
**Repository:** `Sparkmind-obp-off/Lngggraph.agnt`

## 1. Executive decision

Build the runtime with **Python + LangGraph + LangChain on Cloudflare Python Workers**.

| Priority | Component | Responsibility |
|---|---|---|
| 1 | Python | Primary language |
| 2 | LangGraph | Sole agent graph, state, routing, and decision engine |
| 3 | LangChain | Supporting model/tool/retriever/prompt integrations inside graph nodes |
| 4 | Cloudflare Python Workers | Application and API runtime |
| 5 | Cloudflare Workflows | Durable job lifecycle: waits, retries, resume |
| 6 | Cloudflare D1 | Relational data, checkpoints, jobs, audit, usage ledger |
| 7 | Cloudflare R2 | Media and large artifact storage |
| Optional | Durable Objects | Coordination only when a proven requirement exists |

LangGraph is the one and only agent brain. LangChain is a component toolkit used by graph nodes; it must not run a competing autonomous agent loop. Do not create a parallel JS/TS application or custom orchestration framework.

## 2. Product boundary and first vertical slice

The target product is an agentic media/workflow runtime, not merely a prompt form. Its intended flow is:

1. Accept a user brief and validate scope.
2. LangGraph plans the task and records structured state.
3. A policy node checks capability, provider status, quota, budget, and approval.
4. A router selects an eligible adapter. Initially, only deterministic mock adapters are eligible.
5. The job runner executes a bounded step and persists progress.
6. An evaluator checks output metadata and acceptance criteria.
7. The graph may request a bounded revision or finish.
8. The API exposes job status and artifact metadata; binary artifacts are stored in R2 when the binding is configured.

First vertical slice: submit a brief → create a D1 job → run a deterministic LangGraph workflow asynchronously → persist checkpoint/status → return result. Do not start with real media generation.

## 3. Runtime architecture

```text
Client / Studio UI
      |
      v
Cloudflare Python Worker (HTTP API)
      |
      +---- Auth / request validation / rate limit
      |
      v
Policy + capability gate
      |
      v
LangGraph (single agent brain)
      |
      +---- LangChain model/tool/retriever components
      |
      +---- Provider adapter interface (mock-only initially)
      |
      v
Job lifecycle boundary
      |
      +---- Cloudflare Workflows (durable wait/retry/resume; integration must be proven)
      |
      +---- D1 (jobs, state/checkpoints, audit, usage)
      |
      +---- R2 (binary artifacts)
      |
      +---- Optional Durable Object (coordination only)
```

The graph decides what to do. Workflows ensure durable job progression. D1 persists structured state. R2 stores binary files. None of these infrastructure services replaces LangGraph's agent decision logic.

## 4. Python Workers and Pyodide constraints

Cloudflare Python Workers use a Pyodide-based runtime, not a conventional always-on CPython server. A package working on local CPython does not prove it works in Workers.

Before selecting each dependency, verify:
- Pure-Python or supported Pyodide/WASM wheel availability.
- No unsupported native extension, OS thread, subprocess, or filesystem assumption.
- Async/network behavior is compatible with the Worker runtime.
- Package version, license, transitive dependencies, and size are acceptable.
- The exact dependency can be imported and exercised in a local Worker runtime test.

Use asynchronous LangGraph APIs in the Worker: **`ainvoke` and/or `astream`**. Do not use synchronous `invoke` in the Worker unless a current, reproducible runtime test proves it safe; the synchronous Pregel path may depend on `ThreadPoolExecutor`/OS threads unavailable in this environment.

Use `uv` and the current documented `pywrangler` toolchain where applicable. Verify the current Cloudflare docs before pinning commands or configuration.

## 5. LangGraph and LangChain responsibilities

### LangGraph
- Own graph topology, node transitions, state schema, conditional routing, bounded loops, interrupts, and agent decisions.
- Be the only agent orchestration engine.
- Expose asynchronous execution in the Worker.
- Use explicit state schemas and bounded iteration/time budgets.

### LangChain
- Provide compatible chat/model interfaces, tools, retrievers, prompt templates, structured output, and integration packages.
- Be called by graph nodes where useful.
- Must not independently orchestrate a second agent loop.

No provider SDK may bypass the policy gate. All provider access must pass through a common adapter contract.

## 6. Cloudflare service boundaries

### Workers
HTTP/API entrypoint, input validation, authentication/authorization, policy enforcement, and invocation of the graph/job boundary.

### Workflows
Durable job progression, waits, retries, and resume. **Do not assume direct Python Workflow entrypoint support.** Prove the currently supported integration with a minimal test. If a minimal Cloudflare-native bridge is required, document why and request owner approval before introducing it. The bridge must not contain a second agent brain.

### D1
Suggested logical records:
- `projects`: project ownership and metadata.
- `jobs`: status, input reference, workflow/graph identifiers, timestamps, retry count.
- `graph_checkpoints`: LangGraph checkpoint data or package-managed checkpoint tables.
- `artifacts`: R2 object key, MIME type, size, checksum, ownership.
- `provider_registry`: provider capability, status, policy, verified license/pricing metadata.
- `usage_ledger`: estimated/actual usage and approval reference.
- `audit_events`: actor, action, target, decision, timestamp, correlation ID.

Use migrations, indexes, constraints, and explicit ownership checks. Do not mutate a production D1 database without owner approval.

### LangGraph D1 checkpointing
Evaluate Cloudflare's `langgraph-checkpoint-cloudflare-d1` package and its Worker extra (candidate install form: `langgraph-checkpoint-cloudflare-d1[worker]`). Verify current release, API, license, Python version, Pyodide compatibility, and the documented `WorkerCloudflareD1Saver` interface. Do not rely on a README example alone; write a Worker integration test. If incompatible, document a small alternative and its trade-offs.

### R2
Store binary image/video/audio files and large artifacts. Store object keys and metadata in D1, not large binary payloads. Validate content type, size, ownership, and access. Use private-by-default access; signed URLs or authenticated proxy access must be time-limited and scoped.

### Durable Objects
Optional. Add only for demonstrated strongly consistent coordination, session serialization, or concurrency control that D1/Workflows cannot safely provide. Never use DO as a competing agent brain.

## 7. Provider adapter and governance contract

Every adapter must declare:
- provider and model identifier;
- supported capabilities and input/output schema;
- status: `mock`, `disabled`, `enabled`;
- commercial-use/license evidence and review date;
- pricing and free quota evidence, or `unknown`;
- timeout, retry policy, maximum payload, and rate limit;
- whether it can incur charges;
- required approval and kill-switch state.

Initial policy:
- Mock adapters: enabled for tests and local development.
- External model/media providers: disabled.
- Unknown pricing/license/quota: disabled.
- Any potentially billable action: blocked until explicit owner approval.
- No automatic fallback to a paid provider.
- Usage ledger and audit event required for every attempted provider call.

## 8. Security and privacy

- Secrets only through Cloudflare secret bindings; never commit them.
- Validate auth and ownership on every project/job/artifact access.
- Enforce request size, MIME, rate, timeout, and iteration limits.
- Keep artifacts private by default.
- Redact secrets and sensitive payloads from logs.
- Use least privilege for API tokens and service bindings.
- Treat prompts, uploaded files, and provider responses as untrusted data.
- Do not let retrieved content change system policy or tool permissions.
- Record auditable approval references for privileged operations.

## 9. Cost and operational policy

- Rp0-first. No paid plan, resource, credit, top-up, auto-reload, billing activation, or billable call without explicit owner approval.
- Reuse existing Cloudflare account/resources where safe; do not create duplicates.
- No VPS dependency.
- No GitHub Actions, CI/CD, or automatic deployment.
- Manual BYOK deployment only after explicit approval.
- Do not claim free-tier availability without checking current official limits and account-specific constraints.

## 10. Validation gates

| Gate | Evidence required | Failure behavior |
|---|---|---|
| G0 Repository audit | Actual tree, manifests, source, tests, existing bindings | Report gaps; do not assume code exists |
| G1 Python Worker baseline | Worker starts locally using documented toolchain | Stop and diagnose runtime |
| G2 LangGraph | Async graph executes in Worker | No sync fallback without proof |
| G3 LangChain | Selected integration imports and runs in graph node | Remove/replace only with documented evidence |
| G4 D1 persistence | CRUD, migration, ownership, checkpoint round-trip | Do not claim persistence works |
| G5 Workflows | Durable wait/retry/resume proof | Keep integration marked unverified |
| G6 R2 | Private upload/read and metadata round-trip | Keep artifact feature disabled |
| G7 Security/cost | Auth, policy gate, kill switch, ledger, secret scan | Block release |
| G8 Release | All checklist evidence and owner approval | No production deploy |

## 11. Required deliverables

- Working source code and pinned dependency manifest.
- Cloudflare Worker configuration with no secrets.
- D1 migrations and documented bindings.
- Deterministic tests and a Worker-runtime smoke test.
- Provider adapter interface with mock implementation.
- Clear status of Workflows and D1 checkpointer compatibility.
- Updated README, architecture, system prompt, roadmap, deployment, and test checklist.
- Evidence-based handoff with commit SHA and known limitations.

## 12. Official references to verify during execution

- https://developers.cloudflare.com/workers/languages/python/
- https://developers.cloudflare.com/workers/languages/python/packages/
- https://developers.cloudflare.com/workflows/
- https://developers.cloudflare.com/d1/
- https://developers.cloudflare.com/r2/
- https://github.com/cloudflare/langchain-cloudflare
- https://docs.langchain.com/oss/python/langgraph/overview
- https://docs.langchain.com/oss/python/langchain/overview

Documentation is a plan, not runtime proof. Mark each capability `verified`, `partially verified`, `unverified`, or `blocked` with evidence.
