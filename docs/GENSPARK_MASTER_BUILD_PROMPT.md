# Genspark Master Build Prompt — ORVETHEN Python Agentic Runtime

**Execution target:** `Sparkmind-obp-off/Lngggraph.agnt`  
**Primary objective:** turn the repository into a working, testable Python-first agentic runtime foundation.  
**Execution style:** audit first, test-driven, milestone-based, direct GitHub commits, manual Cloudflare BYOK only after approval.

## 0. Read first

Read completely:
- `README.md`
- `docs/MASTER_SYSTEM_PROMPT.md`
- `docs/ARCHITECTURE_VALIDATION_V1.md`
- `docs/IMPLEMENTATION_ROADMAP.md`
- `docs/CLOUDFLARE_BYOK_DEPLOYMENT.md`
- `docs/TESTING_AND_PRODUCTION_CHECKLIST.md`

Treat the Master System Prompt as your operating contract. Treat Architecture as the technical source of truth. Do not start coding before M0 audit.

## 1. Mission

Build a real, modular, verifiable Python-first runtime for ORVETHEN. The first deliverable is a working mock-only vertical slice, not a speculative platform or a polished UI.

Required stack:
- Python.
- Cloudflare Python Workers.
- LangGraph as the only agent brain and orchestration engine.
- LangChain as the supporting model/tool/retriever/prompt integration framework used inside LangGraph nodes.
- Cloudflare D1 for relational records, checkpoints, jobs, audit, and usage.
- Cloudflare R2 for private binary artifacts.
- Cloudflare Workflows for durable lifecycle if the current Python integration can be proven.
- Durable Objects optional only for a demonstrated coordination requirement.

No parallel JS/TS application, no second agent loop, no VPS, no GitHub Actions, no CI/CD.

## 2. Hard constraints

- Rp0-first. No paid resources, plan upgrades, credits, top-ups, auto-reload, billing activation, or billable API calls without explicit owner approval.
- Start with deterministic mocks. External model/image/video/audio providers are disabled.
- Do not create duplicate accounts/resources; reuse existing authorized accounts where possible.
- Do not change production data, schema, resources, DNS, routes, domains, or traffic without explicit approval.
- Do not deploy to production without explicit approval.
- Do not put secrets in GitHub, source, logs, chat, or this prompt. Use Cloudflare secret bindings.
- No automatic deploy or CI/CD.
- If free-tier pricing, quotas, license, or commercial-use terms are unclear, mark unknown and keep the provider disabled.
- Never claim a feature is implemented or verified based only on documentation.

## 3. M0 — Audit before implementation

Inspect the actual current repository:
- branch, HEAD, recent commits, full tree, current changes;
- source files, manifests, lock files, Wrangler config, migrations, tests, docs;
- existing application behavior and deployment setup;
- authorized Cloudflare resources/bindings, read-only first.

Report what exists and what does not. The repository may be documentation-only; do not assume source code exists. Identify the smallest safe starting point and any dependency/runtime risks. Do not create Cloudflare resources.

## 4. M1–M7 — Implement in dependency order

### M1: Python Worker baseline
Verify current official Python Workers docs and toolchain. Create/preserve minimal Python Worker, health endpoint, configuration, and local run instructions. Test actual Worker runtime, not only CPython.

### M2: LangGraph + LangChain
Build typed graph state and bounded nodes: validate → plan → policy → execute_mock → evaluate → complete. LangGraph owns all control flow. Use LangChain within a graph node where useful. Use `ainvoke` or `astream` in Worker context. Avoid thread-based synchronous `invoke` unless proven safe in the exact runtime.

### M3: D1 and checkpointing
Add versioned migrations and test D1 binding access. Verify the current Cloudflare LangGraph D1 checkpointer package, Worker extra, API, license, and Pyodide compatibility. Test save/load/resume. Do not assume package support from README alone.

### M4: Workflows
Prove the actual Python-to-Workflows integration with a minimal wait/retry/resume experiment. Do not assume direct Python entrypoint support. If a bridge is required, document evidence and propose the smallest Cloudflare-native bridge without a second agent brain; stop for approval before material architectural change.

### M5: R2
Implement private artifact upload/read and D1 metadata. Validate ownership, MIME, size, checksum, and access control.

### M6: Provider governance
Implement adapter contract, capability registry, default-disabled external providers, policy gate, kill switch, spend guard, quota/rate limits, timeouts, approval reference, audit, and usage ledger. Mock adapters only.

### M7: First API vertical slice
Implement brief submission → job creation → async graph execution → D1 status/checkpoint → result/status retrieval. Keep UI minimal until this works.

## 5. Test-first requirements

For every behavior change:
1. Write or update a failing test.
2. Implement the smallest change.
3. Run focused tests.
4. Run broader tests.
5. Run a local Python Worker runtime test for critical integrations.
6. Record exact commands, versions, pass/fail counts, and skipped tests.

Test:
- graph state and transitions;
- bounded iteration and timeout;
- async Worker invocation;
- LangChain node integration;
- D1 CRUD and checkpoint round-trip;
- Workflow wait/retry/resume if supported;
- R2 private artifact round-trip;
- auth and ownership denial;
- disabled/unknown-cost provider denial;
- kill switch, rate limit, audit, and usage ledger;
- failure, retry, and idempotency.

A CPython pass does not prove Pyodide/Workers compatibility.

## 6. GitHub delivery

- Work on the existing `main` branch unless a safer repository convention is already present.
- Preserve unrelated work and existing user changes.
- Commit in coherent milestones with descriptive messages.
- Do not rewrite history or force-push.
- Update docs to match verified implementation.
- Include commit SHA, changed files, tests, and limitations in each handoff.
- Do not add CI/CD workflows.

## 7. Cloudflare BYOK and deployment

Follow `docs/CLOUDFLARE_BYOK_DEPLOYMENT.md`. Prepare configuration and commands with placeholders; never request secrets in chat. Use existing authorized Cloudflare account/resources. Local development and local Worker tests may proceed when they are non-billable.

Production resource creation, production migrations, DNS/route changes, real provider activation, and production deployment all require explicit owner approval for the exact action and scope. Stop before those actions.

## 8. Required outputs

- Actual Python Worker source and dependency manifest.
- LangGraph async graph and LangChain integration.
- D1 migrations/checkpoint proof.
- Workflows integration proof or clear blocker.
- R2 artifact interface and private storage proof.
- Mock provider adapters and governance controls.
- Automated tests plus Worker-runtime test evidence.
- Updated documentation.
- GitHub commits and reproducible handoff report.

## 9. Final report format

1. Executive status: complete / partial / blocked.
2. M0 findings and actual repository inventory.
3. Milestones completed and not completed.
4. Changed files and commit SHAs.
5. Exact commands and test results.
6. Worker-runtime compatibility evidence.
7. D1, Workflows, R2, and LangChain/LangGraph verification status.
8. Security and cost policy evidence.
9. Outstanding risks and owner approvals required.
10. Exact next action.

Do not stop after writing another plan. Continue through every safe milestone that can be completed without owner approval. Stop only at a real blocker or approval gate. Never claim production deployment unless it actually happened and was explicitly authorized.
