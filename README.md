# 🍳 CookPal — Data Pipeline

Sistem otomatis untuk mengumpulkan, memproses, dan mengindeks data resep & nutrisi ke **Supabase pgvector** untuk CookPal AI.

## 📋 Tech Stack

- **Python 3.10+**
- **Supabase** — PostgreSQL + pgvector (vector store)
- **BAAI/bge-m3** — Local embedding model (via sentence-transformers)
- **Telegram Bot API** — Ingestion gateway (internal/technical)
- **Google Cloud Service Account** — Google Drive watcher (non-technical contributors)

## 🚀 Quick Start

```bash
# 1. Clone & setup environment
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate

# 2. Install dependencies
pip install -r requirements.txt

# 3. Setup environment variables
cp .env.example .env
# Edit .env with your API keys

# 4. Run Telegram Bot
python -m telegram.bot

# 5. Run Google Drive Watcher
python -m gdrive.pipeline
```

## 📁 Struktur File

```
cookpal-data-pipeline/
├── telegram/
│   ├── bot.py                  # Entry point Telegram bot
│   ├── auth.py                 # Login & passkey system
│   ├── downloader.py           # Download handler semua tipe file
│   ├── pipeline.py             # Trigger chunking & ingest
│   └── config.py               # Users, passkeys, env vars
├── gdrive/
│   ├── watcher.py              # Google Drive Watch API listener
│   ├── downloader.py           # Download file dari Drive
│   └── pipeline.py             # Trigger chunking & ingest
├── core/
│   ├── chunker.py              # Chunking strategy (512 tok, 20% overlap)
│   ├── embedder.py             # BAAI/bge-m3 local embedding
│   ├── upserter.py             # Supabase pgvector upsert
│   └── dedup.py                # SHA-256 content deduplication
├── .env                        # API keys & secrets
├── .env.example                # Template environment variables
├── requirements.txt            # Python dependencies
└── README.md                   # Dokumentasi
```

## 🔐 Data Sources

| Gateway | Deskripsi | User |
|---------|-----------|------|
| 🤖 Telegram Bot | Internal team — manual ingest via bot | 5 authorized users |
| 📁 Google Drive | Non-technical contributors — auto batch | Service account watcher |

## 🗺️ Roadmap

### Phase 1 — MVP (Minggu 1–2)
- [x] Core chunker & embedder
- [ ] Telegram bot dengan login system (5 user, passkey unik)
- [ ] Google Drive watcher (polling/webhook)
- [ ] Test ingest 100 dokumen

### Phase 2 — Hardening (Minggu 3–4)
- [ ] Deduplication via SHA-256
- [ ] Quarantine queue untuk file berkualitas rendah
- [ ] Logging & error alerting (via Telegram notif)
- [ ] Rate limiting & retry dengan exponential backoff

### Phase 3 — Scale (Bulan 2)
- [ ] Batch ingest 50K+ dokumen
- [ ] IVFFlat index tuning (lists = sqrt(total_rows))
- [ ] Redis cache untuk query embedding
- [ ] Dashboard monitoring ingest status
