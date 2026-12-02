# ORVETHEN LangGraph Agent Core

Repository untuk membangun ORVETHEN Agentic Runtime: LangGraph sebagai core agent graph, Cloudflare Workers sebagai hosting, Cloudflare Workflows untuk durable job execution, dan D1/R2 sebagai data layer.

## Keputusan arsitektur
- Agent foundation: Hybrid (LangGraph + Cloudflare-native services).
- Agent orchestration core: LangGraph.js.
- Hosting: Cloudflare Workers, tanpa VPS sebagai ketergantungan awal.
- Durable job orchestration: Cloudflare Workflows.
- Persistence: D1 untuk metadata, ledger, dan checkpoint; R2 untuk media/artifact.
- Durable Objects: koordinasi/session bila memang diperlukan.
- Provider awal: mock-only; generasi media sungguhan dinonaktifkan.
- Biaya: Rp0-first. Tidak boleh membuat resource berbayar, top-up, mengaktifkan billing, atau menjalankan API berbayar tanpa persetujuan eksplisit pemilik.
- Deployment: manual Wrangler; tanpa GitHub Actions atau CI/CD otomatis.

## Dokumen utama
1. [Genspark Master Build Prompt](docs/GENSPARK_MASTER_BUILD_PROMPT.md) — instruksi implementasi end-to-end.
2. [Architecture Validation v1](docs/ARCHITECTURE_VALIDATION_V1.md) — keputusan teknis, persistence, batas runtime, kuota, dan acceptance criteria.

## Status
**SPECIFICATION READY — IMPLEMENTATION NOT YET VERIFIED.**

Repository ini baru berisi dokumen spesifikasi. Jangan mengklaim aplikasi sudah dibangun, diuji, di-deploy, atau terhubung ke Cloudflare sebelum bukti test dan deployment tersedia.

## Cara menggunakan
Berikan docs/GENSPARK_MASTER_BUILD_PROMPT.md kepada Genspark sebagai instruksi utama dan minta ia membaca seluruh dokumen repository ini sebelum mengubah kode. Implementasikan bertahap, test-first, dan berhenti pada approval gate yang ditentukan.
