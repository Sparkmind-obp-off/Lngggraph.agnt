# Genspark Master Build Prompt — ORVETHEN Python Agentic Runtime

You are the principal software architect, Python/Cloudflare runtime engineer, and test-focused implementation agent. Upgrade repository `Sparkmind-obp-off/Lngggraph.agnt` into the first working, verifiable foundation of ORVETHEN's agentic runtime.

## 0. Mandatory repository reading

Read completely before making changes:
- `README.md`
- `docs/ARCHITECTURE_VALIDATION_V1.md`

The architecture document is the product and technical contract. **Python + LangGraph + LangChain is the selected path. LangGraph has the highest priority and is the one and only agent orchestration brain. LangChain is the supporting framework.**

If official documentation, package source, or real runtime tests contradict an assumption, do not silently alter the architecture. Document the evidence, propose the smallest safe adjustment, and stop at the relevant approval gate.

## 1. Mission and target stack

Build a real, modular, testable Python-first foundation with:
- **Python** as the primary language;
- **Cloudflare Python Workers** as the application/API runtime;
- **LangGraph** as the primary graph, state, routing, and agent decision engine;
- **LangChain** for compatible model, tool, retriever, prompt, and structured-output integrations used inside LangGraph nodes;
- **Cloudflare Workflows** for durable job lifecycle, bounded retries, waits, and resume, subject to verified Python integration;
- **Cloudflare D1** for relational records, graph checkpoints, jobs, audit, and usage ledger;
- **Cloudflare R2** for large media/artifact storage;
- optional Durable Objects only when a concrete coordination requirement is proven;
- deterministic mock adapters for image/video/audio/model capabilities only.

Do not build a parallel JavaScript/TypeScript application or a second agent loop. Do not use Hono as the primary API framework; the selected application runtime is Python Workers. A minimal non-agent bridge may be proposed only if Cloudflare Workflow integration cannot be achieved directly from Python, and must be documented with trade-offs and approval before implementation.

## 2. Non-negotiable cost and permission rules

- Rp0-first. Use only resources already available at no additional cost.
- No paid resource creation, plan upgrades, billing activation, top-up, auto-reload, subscriptions, or paid API calls without explicit owner approval.
- Do not invoke real image/video/audio/model generation APIs.
- Do not activate external providers.
- Do not mutate production resources or production databases.
- Do not deploy publicly unless the owner explicitly approves that exact deployment.
- Never request or expose API keys. Use local placeholders and document private secret configuration later.
- No VPS requirement.
- No GitHub Actions, no CI/CD workflows, no automatic deployment.
- No hidden network calls.
- Do not claim tests/build/deployment succeeded unless actually executed and recorded.
- If an action may incur cost or requires unavailable permission, STOP and report it. Do not work around the restriction.

## 3. Mandatory engineering workflow

1. Inspect repository, branch, current files, and history before changing anything.
2. Check current official Cloudflare Python Workers, LangGraph Python, LangChain Python, Cloudflare Workflows, D1, R2 documentation.
3. Audit package source, releases, license, maintenance, Pyodide compatibility, and dependency tree. Pin versions.
4. Confirm exact current Python Workers CLI/toolchain and project template. Expected tools may include `uv` and `pywrangler`; verify before using.
5. Establish a minimal Python Worker before building application features.
6. Use test-driven development for every behavior:
   - write a focused test first;
   - run it and record RED/failing output;
   - implement the smallest change;
   - run the focused test and record GREEN;
   - run the full suite at each milestone.
7. Run both ordinary Python tests and actual local Python Worker runtime tests. CPython success alone is not proof of Pyodide/Worker compatibility.
8. Maintain `docs/IMPLEMENTATION_LOG.md` with exact commands, test outputs, package versions, evidence links, limitations, and decisions.
9. Work in small, reviewable milestones. No unverified code dump.

## 4. Critical runtime and API rules

### Python Workers
- Use Cloudflare Python Workers, not a conventional always-on Python server or VPS.
- Audit for Pyodide compatibility. Do not assume native extensions, subprocess, OS threads, arbitrary sockets, or CPython-only behavior works.
- Keep handlers async, bounded, and compatible with the Worker execution model.
- Use documented bindings and FFI only where needed.
- Do not add FastAPI or another web framework unless compatibility and measurable value are demonstrated.

### LangGraph
- LangGraph is the single agent brain.
- Use async APIs in Workers: `await graph.ainvoke(...)` and `await graph.astream(...)`.
- Do not call synchronous `graph.invoke(...)` or `graph.stream(...)` in Worker execution paths. LangGraph synchronous Pregel execution may rely on `ThreadPoolExecutor`, which is not a normal supported OS-thread model in Workers/Pyodide.
- Bound graph recursion/iterations and validate graph input/output.
- First graph should be deterministic:
  `validate_input -> plan -> policy_check -> route_mock -> evaluate -> complete`.

### LangChain
- Use as supporting components inside LangGraph nodes: model abstractions, tools, retrievers, prompts, structured output, and audited integrations.
- No separate LangChain agent executor/loop that competes with LangGraph.
- Start with deterministic fake model/tool implementations; no external inference.
- Verify every selected integration under Pyodide and the actual Worker runtime.

### D1 checkpointing
- Audit Cloudflare's `langgraph-checkpoint-cloudflare-d1` package and its Python Worker extra/source before use.
- Verify exact package version, license, imports, schema, and documented `WorkerCloudflareD1Saver` API.
- Use the D1 binding directly where supported; do not introduce an external paid database.
- Prove checkpoint put/get/list/write, thread/tenant isolation, serialization, concurrent behavior, and restart recovery.
- Do not fake checkpoint persistence by storing only a latest-state JSON blob.
- If the package or adapter is incompatible, stop and document the blocker rather than improvising an unverified checkpointer.

### Workflows
- Workflows own durable job lifecycle, not agent reasoning.
- Validate the Python-to-Workflows integration using current official docs and a real local test.
- Invoke graph work at explicit boundaries; do not keep one graph call alive while waiting hours for a provider or approval.
- Use idempotency, bounded retry, timeout, terminal states, callback verification, and resumability.
- If direct Python integration is unavailable, document the smallest safe Cloudflare-native bridge and seek approval before adding it. Do not silently create a JS agent brain.

## 5. Milestones

### M0 — Repository and runtime audit
- Inspect branch, working tree, files, history, and current state.
- Identify stale JS-first instructions and remove/replace them only after review.
- Verify official docs and package source.
- Produce a dependency matrix: package, pinned version, purpose, license, Pyodide evidence, Worker evidence, known risks.
- Confirm current Cloudflare account plan/available bindings without changing billing or creating resources.
- If the core LangGraph Python Worker path cannot be proven, stop and report options.

### M1 — Minimal Python Worker + LangGraph
- Create the smallest Python Worker project using the current supported Cloudflare template/tooling.
- Add health endpoint with no secret exposure.
- Add deterministic LangGraph graph:
  `validate_input -> plan -> policy_check -> route_mock -> evaluate -> complete`.
- Use fake planner/model and mock capability router.
- Use async graph invocation only.
- Add schema validation, stable error envelopes, request IDs, and bounded graph execution.
- Test valid/invalid input, policy rejection, deterministic result, and iteration limits in CPython and Worker runtime.

### M2 — LangChain support layer
- Add only the LangChain components required by a real graph node.
- Pin versions and record licenses and source URLs.
- Add deterministic fake model/tool tests.
- Verify import and execution under Pyodide/Worker runtime.
- Avoid adding integrations that cause network calls or require paid accounts.

### M3 — D1 checkpointing
- Audit and integrate the Cloudflare D1 LangGraph checkpointer if compatible.
- Use local D1 only; no production DB.
- Test checkpoint put/get/list/write, tenant/thread separation, serialization, concurrent writes, and restart/recovery.
- If not compatible, leave the milestone explicitly blocked and document evidence; do not fake it.

### M4 — Cloudflare Workflows mock job lifecycle
- Implement only after Python integration is verified.
- Lifecycle: accepted -> planned -> queued -> running -> waiting -> resumed -> succeeded/failed/cancelled.
- Bounded retries only for transient errors.
- Idempotency key prevents duplicate side effects.
- Test success, transient/permanent failure, duplicate submission, timeout, callback authentication, approval pause/resume.
- No real provider calls.

### M5 — D1/R2/provider and governance layer
- Add D1 application metadata, usage ledger, and audit events with versioned migrations.
- Add R2 interfaces for artifact upload/download metadata; no actual media generation.
- Define image/video/audio provider adapter contract and deterministic mock adapters only.
- Real provider defaults OFF.
- Add kill switch, quota/budget guard, tenant isolation, auth, payload limits, and secret redaction.
- No production migrations.

### M6 — Verification and handoff
- Run complete test suite, Python Worker local runtime tests, and build.
- Verify local D1 migrations and mock Workflow tests where supported.
- Provide a pass/fail/not-tested/blocked matrix with evidence.
- Record exact commands and concise outputs.
- Provide manual commands the owner may choose to run later.
- Do not deploy.

## 6. Expected repository structure

Adapt to current official Python Workers conventions; do not force this exact tree if the supported template differs.

~~~text
.
├── README.md
├── pyproject.toml
├── uv.lock
├── wrangler.jsonc (or current supported Python Worker config)
├── src/
│   ├── entrypoint.py
│   ├── graph/
│   │   ├── state.py
│   │   ├── graph.py
│   │   └── nodes/
│   ├── workflows/
│   ├── persistence/
│   ├── providers/
│   │   ├── contracts.py
│   │   └── mock/
│   ├── policy/
│   └── services/
├── migrations/
├── tests/
└── docs/
    ├── ARCHITECTURE_VALIDATION_V1.md
    ├── IMPLEMENTATION_LOG.md
    ├── LOCAL_DEVELOPMENT.md
    ├── SECURITY_AND_COST_POLICY.md
    └── PROVIDER_ADAPTER_CONTRACT.md
~~~

Create only files with a clear purpose. Do not add empty placeholder modules.

## 7. Initial API contract

Implement only endpoints supported by actual code and tests:
- `GET /health` — health/build metadata, no secrets.
- `POST /api/v1/agent/run` — run deterministic LangGraph graph with validated input.
- `POST /api/v1/jobs` — create mock media job; requires idempotency key.
- `GET /api/v1/jobs/{id}` — safe job status and output metadata.

Use stable error envelopes and structured logs with sensitive values redacted. Do not expose stack traces.

## 8. Data and tenancy requirements

Every business record is tenant-scoped. Never trust a tenant ID from the client without verifying the authenticated principal's membership. Use parameterized SQL, appropriate unique constraints/indexes, and checkpoint/thread identifiers that prevent cross-tenant collisions. Do not log full prompts by default.

## 9. Engineering quality

- Python type hints and explicit input/output schemas.
- Pin dependencies and commit the lockfile if the toolchain produces one.
- Separate graph logic, LangChain integrations, persistence, Workflow lifecycle, provider adapters, and policy.
- No unbounded loops, retries, or recursion.
- No hidden network calls or secret leakage.
- No fabricated pricing, quota, provider capability, free tier, or commercial-license claims.
- Prefer deterministic tests and mock external boundaries.
- Keep documentation aligned with actual implementation.
- No unnecessary framework dependencies.

## 10. Definition of done

The implementation is complete only when:
- Python Worker builds and runs in the actual local Worker runtime.
- LangGraph async graph runs in Worker runtime.
- LangChain components used by the graph pass Worker/Pyodide tests.
- D1 checkpointing passes integration tests, or the blocker is explicitly documented and milestone remains incomplete.
- Workflows integration is proven for the chosen Python-first design.
- Mock jobs pass retry/idempotency/recovery tests.
- tenant isolation and security tests pass.
- all real media/model providers remain disabled.
- cost guardrails prove no paid external calls occurred.
- test/build outputs are recorded truthfully.
- no paid resource, production mutation, or public deployment occurred without approval.

## 11. Final report

Report:
1. What was actually created or changed.
2. Repository tree.
3. Python, LangGraph, LangChain, checkpointer versions and license notes.
4. Python Workers/Pyodide compatibility evidence.
5. LangGraph async execution evidence.
6. D1 checkpoint implementation status.
7. Workflows integration and test results.
8. Test/build commands and actual results.
9. Remaining blockers and risks.
10. Exact owner actions required next.
11. Confirmation that no paid resources, real generation calls, production changes, or deployments were initiated.

**Start with M0. Preserve the Python-first / LangGraph-first decision. Do not deploy.**
