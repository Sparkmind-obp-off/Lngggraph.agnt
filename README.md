# ORVETHEN Python Agentic Runtime

Repository pusat untuk membangun fondasi agentic runtime ORVETHEN dengan **Python + LangGraph + LangChain** di Cloudflare.

## Keputusan arsitektur terkunci

1. **Python** — bahasa utama.
2. **LangGraph** — prioritas tertinggi dan satu-satunya agent orchestration / decision engine.
3. **LangChain** — framework pendukung untuk model, tools, retrievers, prompt, dan integrasi yang kompatibel.
4. **Cloudflare Python Workers** — runtime aplikasi dan API.
5. **Cloudflare Workflows** — durable job lifecycle, retry, wait, dan resume; integrasi Python harus dibuktikan.
6. **Cloudflare D1** — metadata, jobs, checkpoint, audit, dan usage ledger.
7. **Cloudflare R2** — file gambar, video, audio, dan artifacts.
8. **Durable Objects** — opsional untuk koordinasi sesi bila benar-benar diperlukan.

LangGraph tetap menjadi satu-satunya otak agent. LangChain melengkapi komponen di dalam node LangGraph; bukan agent loop tandingan. Jalur JavaScript/TypeScript-first sebelumnya sudah digantikan oleh keputusan Python-first.

## Dokumen utama

- [Architecture Validation v2 — Python-first](docs/ARCHITECTURE_VALIDATION_V1.md): arsitektur, runtime constraints, checkpointing, Workflows, security, cost policy, dan acceptance gates.
- [Genspark Master Build Prompt — Python-first](docs/GENSPARK_MASTER_BUILD_PROMPT.md): instruksi implementasi bertahap dan test-first.
- Official Python Workers: https://developers.cloudflare.com/workers/languages/python/
- Cloudflare LangChain integrations: https://github.com/cloudflare/langchain-cloudflare
- LangGraph Python: https://docs.langchain.com/oss/python/langgraph/overview
- LangChain Python: https://docs.langchain.com/oss/python/langchain/overview

## Cost, security, and deployment constraints

- Rp0-first. Tidak boleh membuat resource berbayar, upgrade plan, mengaktifkan billing, top-up, auto-reload, atau melakukan API call berbayar tanpa persetujuan eksplisit pemilik.
- Provider model/media sungguhan OFF; mock-only pada tahap awal.
- Tidak ada VPS sebagai ketergantungan.
- Tidak ada GitHub Actions, CI/CD, atau deploy otomatis.
- Deployment manual menggunakan toolchain Python Workers yang didokumentasikan saat implementasi; tidak dijalankan tanpa approval eksplisit.
- Tidak ada perubahan database atau resource produksi tanpa approval eksplisit.
- Secrets hanya melalui mekanisme secret Cloudflare; jangan pernah commit atau meminta secret dikirim melalui chat.

## Status

**SPECIFICATION UPDATED — IMPLEMENTATION NOT YET VERIFIED.**

Dokumen arsitektur dan prompt sudah diarahkan ke Python-first. Ini belum berarti aplikasi telah diimplementasikan, dependency sudah kompatibel, test sudah lulus, atau runtime sudah berhasil deploy. Semua klaim tersebut memerlukan bukti aktual dari implementasi dan pengujian.
