# Cloudflare BYOK Deployment Guide

**Purpose:** prepare and operate the ORVETHEN Python Worker using the owner's existing Cloudflare account and credentials.  
**Default:** local-only, Rp0-first, manual deployment. This document is not permission to deploy.

## 1. BYOK principles

- Use the owner's existing Cloudflare account and existing resources first.
- Never ask for API tokens, account IDs, or secrets in chat.
- Never commit secrets or credentials.
- Do not create or upgrade paid resources, activate billing, or make billable calls without explicit approval.
- No VPS, GitHub Actions, CI/CD, or auto-deploy.
- Local development is allowed only when it does not create paid resources or mutate production.
- Production changes require explicit approval for the exact resource, change, and timing.

## 2. Preflight inventory

Before setup, record:
- Cloudflare account already authorized and account alias (do not print credentials).
- Existing Worker name and environment.
- Existing D1 database names/IDs and migration state.
- Existing R2 bucket names and access configuration.
- Existing Workflow bindings and current support status.
- Existing custom domain, DNS, and routes.
- Current plan/limits and whether any proposed action could incur charges.

Use read-only inspection first. Do not create a new account, database, bucket, Worker, Workflow, domain, or route merely because one is absent. Present the smallest required resource plan and wait for approval if resource creation or billing exposure is involved.

## 3. Toolchain

Verify the current Cloudflare Python Workers documentation before pinning versions:
- Python version supported by the current runtime.
- `uv` installation and version.
- `pywrangler` package and version.
- Node.js requirement, if any, for the toolchain.
- Current `python_workers` compatibility flag and configuration schema.

Typical documented workflow may include:
```bash
uvx --from workers-py pywrangler init
uv run pywrangler dev
uv run pywrangler deploy
```

These commands are examples, not a guarantee that current CLI versions or repository setup are identical. Inspect the generated project and current official docs before running them. Do not initialize over existing files.

## 4. Configuration and bindings

Keep non-secret configuration in the Worker config file and use placeholders in committed examples. Typical bindings may include:
- D1 binding, e.g. `DB`.
- R2 binding, e.g. `ASSETS`.
- Workflow binding, only after Python integration is verified.
- Optional Durable Object binding, only when justified.
- Environment variables for non-secret flags and limits.

Keep provider integrations disabled by default. A configuration example must not contain live provider keys or production identifiers.

## 5. Secrets

Set secrets using the Cloudflare CLI or dashboard after verifying the current command syntax. Example pattern:
```bash
wrangler secret put SECRET_NAME
```

Use secret names only in docs. Never echo secret values, put them in shell history where avoidable, or paste them into chat. Do not create or enable a paid provider secret unless the owner has approved that provider and the expected cost.

## 6. Local development

1. Confirm the current branch and clean/understood working tree.
2. Install only pinned dependencies that are compatible with the Worker runtime.
3. Run unit tests.
4. Run the local Python Worker with the verified `pywrangler` command.
5. Exercise health endpoint and mock-only graph flow.
6. Test D1/R2 using local or explicitly designated non-production resources.
7. Verify logs do not expose secrets or user payloads.

Do not point local tests at production D1/R2 unless specifically approved.

## 7. Manual deployment preparation

Before asking for approval, prepare a deployment plan containing:
- target account/environment and Worker name;
- exact branch and commit SHA;
- exact files/config changes;
- D1/R2/Workflow bindings and resource IDs (non-secret identifiers only);
- migration list and expected schema/data effects;
- route/domain/DNS effects;
- pricing/plan/quota impact, including unknowns;
- rollback procedure;
- smoke tests and success criteria.

If any item is unknown, do not deploy. If any action may incur a charge, disclose the amount or uncertainty and wait.

## 8. Approval gate

Obtain explicit owner approval before:
- creating or changing production resources;
- running production migrations;
- changing DNS, routes, custom domains, or access rules;
- deploying or promoting production code;
- enabling real external model/media providers;
- activating paid features or billable calls.

Approval for one action does not authorize other actions. Do not interpret a general request to "finish the project" as production deployment approval.

## 9. Deploy and verify (only after approval)

After approval:
1. Re-check the approved branch/commit and target environment.
2. Confirm secrets exist without displaying values.
3. Confirm bindings point to the approved resources.
4. Run the approved migration plan.
5. Deploy manually with the current documented CLI.
6. Capture deployment identifier and URL.
7. Run health, auth, graph, D1, R2, and error-path smoke tests.
8. Verify logs, usage, and billing/limits.
9. Confirm rollback readiness.

Never report success until the deployment command and post-deploy checks have succeeded.

## 10. Rollback

Prepare rollback before deployment. Depending on the change, this may mean restoring the previous Worker version, reverting code, or applying a forward-fix migration. Do not assume D1 schema rollback is safe. Never delete data or resources as a rollback shortcut without explicit approval.

## Official documentation

- https://developers.cloudflare.com/workers/languages/python/
- https://developers.cloudflare.com/workers/wrangler/
- https://developers.cloudflare.com/d1/
- https://developers.cloudflare.com/r2/
- https://developers.cloudflare.com/workflows/
