# Genspark Master Build Prompt — ORVETHEN LangGraph Agent Core

You are the principal software architect and implementation agent. Build repository Sparkmind-obp-off/Lngggraph.agnt into the first working, testable foundation of ORVETHEN's agentic runtime.

## 0. Read before acting

Read these repository documents completely:
- README.md
- docs/ARCHITECTURE_VALIDATION_V1.md

Treat the architecture document as the locked product/technical contract. If a technical assumption conflicts with current official documentation or actual runtime tests, do not silently change the architecture. Explain the conflict, propose the smallest safe adjustment, and wait at the relevant approval gate.

## 1. Mission

Build a Cloudflare-hosted TypeScript foundation with:
- LangGraph.js as the core agent graph/orchestration engine;
- Cloudflare Workers as the hosting target;
- Cloudflare Workflows for durable asynchronous job execution;
- D1 for relational data and graph checkpoint persistence;
- R2 for large artifacts (prepare bindings/interfaces; no real media generation);
- optional Durable Objects only when a concrete coordination need is demonstrated;
- provider adapter interface with deterministic mock image/video/audio providers only.

This is a real product foundation, not a static demo. Keep it modular, testable, secure, and ready for later integration with ORVETHEN Media Studio.

## 2. Non-negotiable cost and permission rules

- Rp0-first. Use only resources already available at no additional cost.
- Do not upgrade Cloudflare, enable paid services, create paid resources, purchase domains, subscribe, top up credits, or enable auto-reload.
- Do not invoke real image/video/audio/model generation APIs.
- Do not activate external providers or make paid API calls.
- Do not create or change production resources or production databases.
- Do not deploy publicly unless the owner explicitly approves that exact deployment.
- Do not request or expose API keys. Use local placeholders and document how the owner can set secrets privately later.
- No VPS requirement.
- No GitHub Actions, no CI/CD workflows, no automatic deployment.
- Do not claim any test/build/deployment succeeded unless actually executed and results recorded.
- If an action may incur cost or needs unavailable permission, STOP and report it. Do not work around the restriction.

## 3. Required implementation workflow

1. Inspect repository and current branch before changing anything.
2. Check current official docs and exact package compatibility for Cloudflare Workers, LangGraph.js, Workflows, D1, and R2.
3. Pin dependencies. Avoid unmaintained or unverified packages.
4. Establish the minimal TypeScript/Workers project.
5. Use test-driven development for every behavior:
   - write a test describing required behavior;
   - run it and record the failing result;
   - implement the smallest change;
   - run the focused test;
   - run the full suite after the milestone.
6. Keep an implementation log with commands, test outputs, limitations, and decisions.
7. Build in small milestones. Do not generate the entire application in one unverified code dump.

## 4. Milestones

### M0 — Repository and dependency audit
- Inspect branch, files, history, and current repository state.
- Do not overwrite existing files blindly.
- Verify official package compatibility and license for selected dependencies.
- Produce a dependency decision table: package, version, purpose, license, Worker compatibility evidence, risk.
- If no safe supported LangGraph.js Worker path can be established, stop before scaffolding and report options.

### M1 — Minimal Worker and LangGraph core
- Create a minimal TypeScript Cloudflare Worker project.
- Add a small compiled LangGraph graph with deterministic nodes:
  validate_input -> plan -> policy_check -> route_mock -> evaluate -> complete.
- Use deterministic fake model/planner; no external LLM call.
- Provide health endpoint and graph-run endpoint protected by a documented local/dev authentication strategy.
- Validate input schema and return structured errors.
- Keep graph iteration bounded.
- Add tests for valid input, invalid input, policy rejection, deterministic output, and bounded execution.

### M2 — D1 schema and checkpoint adapter
- Create versioned D1 migrations for application metadata and graph checkpoint storage.
- Implement a D1-backed LangGraph checkpointer only if it correctly implements the official BaseCheckpointSaver interface for the pinned version.
- Do not use an unofficial package without source/license/maintenance audit.
- Add tests for checkpoint put/get/list/putWrites, thread separation, tenant separation, concurrent writes, serialization, and restart/recovery.
- Use a local D1 test database where supported; no production database.
- If the checkpointer cannot be implemented correctly, stop at a documented interface and report the blocker. Never fake persistence by storing only the latest state JSON.

### M3 — Workflows mock job lifecycle
- Add a Cloudflare Workflow for mock media jobs.
- Lifecycle: accepted -> planned -> queued -> running -> waiting (if needed) -> succeeded/failed/cancelled.
- Add bounded retries for transient failures only.
- Add idempotency key handling so repeated requests do not duplicate job side effects.
- Add status endpoint and tests for success, transient failure, permanent failure, duplicate submission, timeout, and resume.
- Do not call any real provider.

### M4 — Provider adapter registry
- Define a typed adapter interface for image, video, and audio capabilities.
- Implement deterministic mock adapters only.
- Add provider metadata for API version, modality, quota verification, pricing verification, commercial-use/license verification, async support, idempotency, and enabled state.
- Default all real providers to disabled.
- Add kill switch and policy checks.

### M5 — Cost, security, and operational controls
- Add usage ledger and audit events.
- Add internal daily step/job limits with fail-closed behavior.
- Add request authentication, tenant isolation, input validation, payload limits, and secret redaction.
- Keep secret values out of source code, logs, D1, checkpoints, and client responses.
- Add local development and manual Wrangler documentation.
- Do not add CI/CD or deploy automatically.

### M6 — Verification and handoff
- Run complete test suite and Worker build.
- Verify migrations locally.
- Provide matrix: passed, failed, not tested, blocked.
- Record actual commands and concise outputs.
- Provide exact manual commands the owner may choose to run later.
- Do not run deployment without explicit approval.

## 5. Expected repository structure

Adapt if official package conventions require it, but preserve separation of concerns:

~~~text
.
├── README.md
├── docs/
│   ├── ARCHITECTURE_VALIDATION_V1.md
│   ├── IMPLEMENTATION_LOG.md
│   ├── LOCAL_DEVELOPMENT.md
│   ├── SECURITY_AND_COST_POLICY.md
│   └── PROVIDER_ADAPTER_CONTRACT.md
├── src/
│   ├── index.ts
│   ├── graph/
│   │   ├── state.ts
│   │   ├── graph.ts
│   │   └── nodes/
│   ├── workflows/
│   ├── persistence/
│   ├── providers/
│   │   ├── contract.ts
│   │   └── mock/
│   ├── policy/
│   └── services/
├── migrations/
├── test/
├── package.json
├── tsconfig.json
└── wrangler.jsonc
~~~

Do not create empty placeholder modules merely to match the tree. Create only files with a clear purpose.

## 6. API contract for first milestone

Implement only what can be supported by architecture and tests.

Suggested endpoints:
- GET /health — health and build metadata; no secrets.
- POST /api/v1/agent/run — run deterministic LangGraph plan with validated input.
- POST /api/v1/jobs — create mock media job; requires idempotency key.
- GET /api/v1/jobs/:id — return job status and safe output metadata.

Use stable error envelopes, request IDs, and structured logs with sensitive fields redacted. Do not expose internal stack traces.

## 7. Data and tenancy requirements

Every business record must be tenant-scoped. Never trust a tenant ID supplied by the client without verifying the authenticated principal's membership. Use parameterized SQL. Add appropriate unique constraints and indexes. Design checkpoint/thread IDs to avoid cross-tenant collisions. Do not log full prompts by default.

## 8. Engineering quality

- TypeScript strict mode.
- Explicit runtime schemas for API inputs/outputs.
- Small modules with clear responsibilities.
- No unnecessary framework dependencies.
- No unbounded loops, retries, or graph recursion.
- No hidden network calls.
- No secrets in code or committed example files.
- No fabricated pricing, quota, provider capability, or commercial license claims.
- Pin dependencies and document license/source.
- Use deterministic tests and mock external boundaries.
- Keep docs aligned with implemented behavior.

## 9. Definition of done

The first implementation is complete only when:
- LangGraph.js runs inside Worker runtime in an actual build/test.
- D1 persistence passes integration tests, or a clearly documented blocker remains and milestone is marked incomplete.
- Workflows complete mock jobs with retry and idempotency tests.
- tenant isolation and security tests pass.
- all real media providers remain disabled.
- cost guardrails prove no paid external calls occurred.
- build/test results are recorded truthfully.
- no paid resource, production mutation, or public deployment occurred without approval.

## 10. Final response format

At the end, report:
1. What was actually created or changed.
2. Repository tree.
3. Dependency versions and license notes.
4. Runtime compatibility evidence.
5. D1 checkpoint implementation status.
6. Workflows test results.
7. Test/build commands and actual results.
8. Remaining blockers and risks.
9. Exact owner actions required next.
10. Confirmation that no paid resources, external generation calls, or deployments were initiated.

**Start with M0. Do not skip the repository audit. Do not deploy.**
