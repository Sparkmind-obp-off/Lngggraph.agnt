# ORVETHEN Implementation Roadmap

**Goal:** deliver the smallest reliable Python-first agentic runtime, then expand only when the foundation is verified.  
**Execution mode:** Genspark agent + existing authorized GitHub/Cloudflare accounts; manual steps where required.  
**Cost policy:** Rp0-first; mock-only until owner approval.

## Milestone overview

| Milestone | Outcome | Exit evidence |
|---|---|---|
| M0 — Audit | Accurate repository and account/resource inventory | Tree, branch, manifests, code, tests, bindings, risks |
| M1 — Worker baseline | Minimal Python Worker starts locally | Runtime smoke test and reproducible command |
| M2 — Agent core | Async LangGraph graph + LangChain node integration | Worker-runtime graph test |
| M3 — Persistence | D1 records and checkpoint round-trip | Migration + CRUD/checkpoint tests |
| M4 — Durable jobs | Workflows integration or documented blocker | Wait/retry/resume test; no assumed support |
| M5 — Artifacts | Private R2 upload/read and metadata | Artifact round-trip and access-control tests |
| M6 — Governance | Provider registry, spend guard, kill switch, audit | Policy tests and negative tests |
| M7 — Studio/API slice | Brief → job → graph → persisted result → status API | End-to-end mock-only test |
| M8 — Release readiness | Security, operational, documentation review | Completed checklist and owner review |
| M9 — Production deployment | Manual BYOK deployment, only after approval | Deployment evidence and post-deploy checks |

## M0 — Repository and environment audit

Inspect:
- Repository tree, branch, HEAD, recent commits, and uncommitted changes.
- Existing Python/JS source, `pyproject.toml`, lock files, `wrangler.jsonc`, migrations, tests, docs, and secrets references.
- Existing Cloudflare account, Worker, D1, R2, Workflow bindings only through authorized read access.
- Existing provider keys and integrations without exposing secret values.

Deliver an inventory table with: item, found/not found, evidence, status, action. Do not create resources. If the repository is docs-only, say so and create a minimal implementation plan.

## M1 — Python Worker baseline

- Verify current official Cloudflare Python Workers documentation and `pywrangler` toolchain.
- Bootstrap only if the repository has no existing compatible app; preserve existing files.
- Add minimal HTTP health endpoint, typed configuration, and safe error handling.
- Keep secrets and production bindings absent from committed config.
- Run local Worker smoke test; record tool versions and commands.

Exit: Worker starts locally and returns deterministic health response.

## M2 — LangGraph + LangChain core

- Define typed graph state and a small graph with validate → plan → policy → execute_mock → evaluate → complete nodes.
- Use LangGraph as the sole decision engine.
- Use LangChain in at least one meaningful graph node (e.g. prompt/model interface behind a mockable boundary) without introducing a second agent loop.
- Use `ainvoke`/ `astream` in Worker context.
- Bound graph recursion, node runtime, and payload size.
- Add unit and Worker-runtime tests.

Exit: asynchronous graph executes in the local Python Worker runtime with deterministic output.

## M3 — D1 persistence and checkpointing

- Define versioned migrations for projects, jobs, artifacts, provider registry, usage ledger, and audit events.
- Verify D1 binding access from Python Worker.
- Evaluate the Cloudflare LangGraph D1 checkpointer and Worker adapter against current package source and Pyodide constraints.
- Test checkpoint save/load/resume. If incompatible, document a minimal alternative before implementing it.
- Enforce owner scoping and transactional consistency where supported.

Exit: job and graph state persist and can be resumed in tests. No production DB mutation.

## M4 — Cloudflare Workflows

- Verify whether the current Workflows interface can be invoked from Python Workers and what syntax/runtime boundary is supported.
- Build the smallest experiment for durable wait, retry, and resume.
- If direct integration is unavailable, document evidence and propose a minimal Cloudflare-native bridge; no parallel agent brain.
- Do not deploy a Workflow or create billable resources.

Exit: local/integration evidence for durable lifecycle, or an explicit documented blocker with a safe fallback plan.

## M5 — R2 artifacts

- Implement an artifact storage interface and mock adapter first.
- Verify R2 binding access from Python Worker.
- Implement private object upload/read, content-type and size validation, checksum/metadata, and D1 metadata record.
- Add authorization tests for cross-user access denial.

Exit: private artifact round-trip passes in a local test environment.

## M6 — Provider governance

- Create provider capability registry and adapter interface.
- Add allow/deny policy, spend guard, quota/rate limit, timeout, kill switch, approval reference, usage ledger, and audit event.
- Default every external provider to disabled.
- Build deterministic mock image/video/audio/model adapters.
- Verify license, commercial-use terms, pricing, and quotas before any provider is proposed for activation.

Exit: tests prove disabled, unknown-price, over-budget, and unapproved calls are blocked.

## M7 — First usable API/Studio slice

Implement the smallest useful API:
- create project or use a seeded local test project;
- submit brief and validate it;
- create job and correlation ID;
- execute graph asynchronously;
- persist status and result metadata;
- expose status/result endpoint;
- store optional test artifact in R2.

Do not spend time on polished UI before the API and state lifecycle are reliable.

Exit: end-to-end mock-only test proves brief → job → graph → D1 → result/status.

## M8 — Release readiness

Complete the testing and production checklist. Review authentication, authorization, secrets, D1/R2 access, quotas, failure handling, observability, migrations, backup/recovery, documentation, and rollback.

Exit: all required tests pass; remaining risks are documented; owner has reviewed the release plan.

## M9 — Manual Cloudflare BYOK deployment

This milestone is approval-gated. Prepare a deployment plan with exact resource names, bindings, migration effects, expected costs/limits, rollback, and DNS/route impact. Do not deploy, create/modify production resources, run production migrations, or alter DNS until the owner explicitly approves the exact scope.

After approval, use the existing account and manual Wrangler/pywrangler workflow. No CI/CD or auto-deploy.

## Definition of done

A milestone is done only when:
- Acceptance criteria have reproducible evidence.
- Tests were actually run and results recorded.
- Security and cost constraints are satisfied.
- Docs reflect actual behavior, not intention.
- GitHub commit SHA and changed-file list are recorded.
- Unverified integrations are explicitly marked unverified.

## Priority rule

If time or compatibility limits force trade-offs, prioritize in this order:
1. Worker runtime baseline.
2. LangGraph async execution.
3. LangChain integration inside graph node.
4. D1 persistence/checkpoint.
5. Job lifecycle durability.
6. R2 artifact storage.
7. Provider governance and mock adapters.
8. Studio UI and optional coordination.
