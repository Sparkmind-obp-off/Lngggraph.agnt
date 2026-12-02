# Testing and Production Readiness Checklist

**Rp0-first policy:** no paid resources, billing activation, plan upgrade, top-up, auto-reload, subscription, or paid API call without explicit owner approval. No VPS, CI/CD, or automatic deployment.

Use this checklist as an evidence register. Mark each item **PASS**, **FAIL**, **BLOCKED**, or **NOT APPLICABLE**, and include the command, artifact, or observation supporting the result. Do not mark a check complete from code inspection alone when runtime evidence is required.

## A. Repository and build

- [ ] Branch, HEAD, and working tree recorded.
- [ ] Existing source/configuration reviewed; no unrelated changes overwritten.
- [ ] Python version and dependency lock are pinned.
- [ ] Dependency licenses and transitive dependencies reviewed.
- [ ] Pyodide/Workers compatibility checked for every runtime dependency.
- [ ] No secrets, credentials, or production identifiers committed.
- [ ] No GitHub Actions, CI/CD, or auto-deploy added.

## B. Python Worker runtime

- [ ] Python Worker starts with current documented toolchain.
- [ ] Health endpoint returns deterministic response.
- [ ] Request validation and error handling work.
- [ ] Worker-runtime test executed (not just CPython).
- [ ] Async behavior works without unsupported OS threads/subprocesses.
- [ ] Payload, execution time, and concurrency limits are enforced.

## C. LangGraph and LangChain

- [ ] LangGraph is the only agent orchestration engine.
- [ ] Graph state schema and transitions are explicit.
- [ ] Graph uses bounded loops, retries, and recursion limits.
- [ ] Worker calls async `ainvoke` or `astream`.
- [ ] LangChain integration runs inside a graph node.
- [ ] No parallel LangChain agent loop or second orchestration engine exists.
- [ ] Failure and cancellation paths are tested.

## D. D1 and checkpoints

- [ ] Migrations are versioned and reproducible.
- [ ] D1 binding is available from Python Worker.
- [ ] CRUD, constraints, indexes, and ownership checks pass.
- [ ] LangGraph checkpoint save/load/resume passes in Worker runtime.
- [ ] Checkpointer package/version/license/API compatibility is recorded.
- [ ] Production migration is not run without explicit approval.

## E. Workflows

- [ ] Actual Python-to-Workflows invocation path is documented.
- [ ] Durable wait is tested.
- [ ] Retry behavior is bounded and idempotent.
- [ ] Resume behavior is tested after interruption.
- [ ] If unsupported, blocker and approved alternative are documented.
- [ ] No second agent brain has been introduced in a bridge.

## F. R2 artifacts

- [ ] Private upload/read round-trip passes.
- [ ] MIME type and size are validated.
- [ ] Object checksum and metadata are stored.
- [ ] D1 metadata maps to the correct object key.
- [ ] Cross-owner access is denied.
- [ ] Signed or proxied access is scoped and time-limited.

## G. Provider and cost governance

- [ ] External providers default to disabled.
- [ ] Mock adapters are deterministic.
- [ ] Unknown pricing/quota/license blocks activation.
- [ ] No automatic fallback to a paid provider.
- [ ] Spend guard and quota/rate limits are tested.
- [ ] Kill switch blocks new provider calls.
- [ ] Approval reference is required for billable calls.
- [ ] Usage ledger and audit event are written for attempts.
- [ ] No real media/model API call occurred without owner approval.

## H. Security and privacy

- [ ] Authentication is enforced on protected endpoints.
- [ ] Project, job, and artifact ownership are enforced.
- [ ] Secrets are only in approved secret bindings.
- [ ] Logs redact secrets and sensitive data.
- [ ] Prompt injection/untrusted provider output cannot override system policy.
- [ ] Request size, MIME, timeout, rate, and recursion limits are enforced.
- [ ] Least-privilege tokens and bindings are used.
- [ ] Private artifacts are private by default.

## I. Operations and deployment

- [ ] Existing Cloudflare resources were inspected before proposing new ones.
- [ ] Free-tier limits and possible charges were verified from current official sources.
- [ ] Deployment plan names exact target environment and commit.
- [ ] D1 migration effects are reviewed.
- [ ] DNS/routes/domain effects are reviewed.
- [ ] Rollback procedure is prepared and tested where possible.
- [ ] Explicit owner approval recorded for production changes.
- [ ] Manual deployment only; no CI/CD or auto-deploy.
- [ ] Post-deploy health/auth/graph/D1/R2 smoke tests pass.
- [ ] Billing and usage checked after deployment.

## J. Release decision

Release status:
- [ ] READY FOR OWNER REVIEW
- [ ] APPROVED FOR PRODUCTION DEPLOYMENT (approval evidence linked)
- [ ] DEPLOYED AND VERIFIED
- [ ] BLOCKED

Required release evidence:
- Commit SHA:
- Environment:
- Test commands and results:
- Worker-runtime test evidence:
- D1/Workflows/R2 status:
- Security review:
- Cost/quota review:
- Known limitations:
- Rollback plan:
- Owner approval reference:

A completed checklist is not itself deployment authorization. Production deployment remains a separate explicit owner decision.
