# ORVETHEN Python Agentic Runtime

Repository sumber kebenaran untuk fondasi ORVETHEN Agentic Runtime.

## Keputusan terkunci
- Python adalah bahasa utama.
- LangGraph adalah satu-satunya agent brain: state, graph, routing, policy, dan keputusan.
- LangChain adalah framework pendukung untuk model/tools/retrievers/prompts yang dipanggil dari node LangGraph; bukan agent loop kedua.
- Cloudflare Python Workers adalah runtime aplikasi/API.
- Cloudflare Workflows menangani durable job lifecycle setelah integrasi Python terbukti.
- D1 untuk metadata, jobs, checkpoints, audit, usage ledger.
- R2 untuk media dan artifacts.
- Durable Objects opsional untuk koordinasi yang benar-benar diperlukan.
- Provider generation sungguhan OFF; gunakan deterministic mocks.

## Dokumen utama
1. [Master System Prompt](docs/MASTER_SYSTEM_PROMPT.md)
2. [Architecture Validation](docs/ARCHITECTURE_VALIDATION_V1.md)
3. [Implementation Roadmap](docs/IMPLEMENTATION_ROADMAP.md)
4. [Genspark Master Build Prompt](docs/GENSPARK_MASTER_BUILD_PROMPT.md)
5. [Cloudflare BYOK Deployment](docs/CLOUDFLARE_BYOK_DEPLOYMENT.md)
6. [Testing & Production Checklist](docs/TESTING_AND_PRODUCTION_CHECKLIST.md)

## Aturan biaya, keamanan, dan deployment
- Rp0-first. Tidak boleh membuat resource berbayar, upgrade plan, billing, top-up, auto-reload, subscription, atau paid API call tanpa approval eksplisit.
- Tidak ada VPS, GitHub Actions, CI/CD, atau automatic deploy.
- Tidak ada real provider calls pada tahap awal.
- Tidak ada production DB/resource mutation atau public deployment tanpa approval spesifik.
- Secrets hanya melalui private environment/Cloudflare Worker Secrets. Jangan commit, print, atau minta secret di chat.
- Verifikasi pricing, quota, license, dan compatibility dari sumber resmi; fail closed bila tidak jelas.

## Status
**DOCUMENTATION UPDATED — APPLICATION IMPLEMENTATION NOT VERIFIED.**
Dokumentasi bukan bukti bahwa aplikasi sudah dibuat, test lulus, runtime kompatibel, atau sudah deploy. Genspark harus mulai dari M0 audit dan melaporkan bukti aktual.
