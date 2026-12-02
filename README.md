# ORVETHEN Python Agentic Runtime

Python-first foundation for ORVETHEN's agentic media and workflow runtime.

## Locked architecture

- **Python** is the primary implementation language.
- **LangGraph** is the only agent orchestration and decision engine.
- **LangChain** supplies compatible models, tools, retrievers, prompts, and integrations inside LangGraph nodes.
- **Cloudflare Python Workers** is the application/API runtime.
- **Cloudflare Workflows** owns durable job lifecycle (wait, retry, resume), subject to verified Python integration.
- **Cloudflare D1** stores projects, jobs, graph checkpoints, audit events, and usage records.
- **Cloudflare R2** stores generated media and large artifacts.
- **Durable Objects** are optional coordination primitives, not another agent brain.

LangGraph and LangChain have distinct responsibilities. Do not create a second orchestration loop or a parallel JavaScript/TypeScript implementation.

## Documentation — read in this order

1. [Master System Prompt](docs/MASTER_SYSTEM_PROMPT.md) — permanent operating contract, permissions, quality bar, and decision rules for the execution agent.
2. [Architecture Validation](docs/ARCHITECTURE_VALIDATION_V1.md) — technical architecture, Python Workers/Pyodide constraints, persistence, workflow boundaries, and compatibility risks.
3. [Implementation Roadmap](docs/IMPLEMENTATION_ROADMAP.md) — milestone sequence, dependencies, evidence, and acceptance criteria.
4. [Genspark Master Build Prompt](docs/GENSPARK_MASTER_BUILD_PROMPT.md) — one-shot execution brief for Genspark, with stop conditions and handoff format.
5. [Cloudflare BYOK Deployment](docs/CLOUDFLARE_BYOK_DEPLOYMENT.md) — safe manual configuration and deployment procedure.
6. [Testing and Production Checklist](docs/TESTING_AND_PRODUCTION_CHECKLIST.md) — test matrix, security checks, release gates, and post-deploy verification.

## Operating constraints

- **Rp0-first:** no paid resource, paid plan, credit purchase, top-up, auto-reload, billing activation, or billable API call without explicit owner approval.
- Start with deterministic mocks. Real model/image/video/audio provider adapters remain disabled until separately approved.
- No VPS dependency. No GitHub Actions or CI/CD. No automatic deploy.
- Manual Cloudflare BYOK only, using existing authorized accounts/resources wherever possible.
- Never paste secrets into chat, source files, logs, prompts, or GitHub. Use Cloudflare secrets.
- No production database mutation, production resource creation, DNS change, or production deployment without explicit owner approval.
- Do not claim a provider, package, runtime integration, test, or deployment is verified unless there is reproducible evidence.
- If a free-tier quota, license, or compatibility is unclear, stop and report it; do not assume it is free.

## Current implementation status

The repository's architecture and execution contract are documented. Documentation is not proof that the application has been implemented. The execution agent must first audit the actual repository, then build and verify the smallest working vertical slice. Report missing source code, manifests, tests, bindings, and runtime support honestly.

## Official references

- Cloudflare Python Workers: https://developers.cloudflare.com/workers/languages/python/
- Cloudflare Python Workers examples: https://github.com/cloudflare/python-workers-examples
- Cloudflare LangChain integrations: https://github.com/cloudflare/langchain-cloudflare
- LangGraph Python: https://docs.langchain.com/oss/python/langgraph/overview
- LangChain Python: https://docs.langchain.com/oss/python/langchain/overview
- Cloudflare D1: https://developers.cloudflare.com/d1/
- Cloudflare R2: https://developers.cloudflare.com/r2/
- Cloudflare Workflows: https://developers.cloudflare.com/workflows/
