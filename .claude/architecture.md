# cookpal-data-pipeline — Architecture

## Role of This Folder

This folder is the **data ingestion layer** of CookPal AI.

Its only job is to get raw data from external sources, process it into
embeddable chunks, generate vector embeddings, and write them into
Supabase pgvector. Once a file is ingested, this pipeline's work is done.

This folder does NOT handle user queries, LLM calls, or AI responses.
That is the responsibility of `cookpal.rag`.

---

## Where This Fits in the Full System

```
┌─────────────────────────────────────────────────────┐
│             cookpal-data-pipeline                   │  ← YOU ARE HERE
│                                                     │
│  [Telegram Bot]  ──┐                                │
│                    ├──► clean ──► chunk ──► embed   │
│  [Google Drive] ──┘                    │            │
│                                        ▼            │
│                               Supabase pgvector      │
└────────────────────────────────────────┬────────────┘
                                         │  (shared database)
┌────────────────────────────────────────▼────────────┐
│                  cookpal.rag                        │
│                                                     │
│  user query ──► embed query ──► similarity search   │
│                                       │             │
│                               retrieve top-K chunks  │
│                                       │             │
│                          construct prompt + context  │
│                                       │             │
│                              LLM call (Groq/Claude)  │
│                                       │             │
│                              response to user ✓     │
└─────────────────────────────────────────────────────┘
```

---

## Responsibility Boundary

| Task                              | This folder | cookpal.rag |
|-----------------------------------|:-----------:|:-----------:|
| Receive file from Telegram/Drive  | ✅           | ❌           |
| Clean & normalize raw text        | ✅           | ❌           |
| Chunk documents                   | ✅           | ❌           |
| Embed documents (ingest-time)     | ✅           | ❌           |
| Write vectors to Supabase         | ✅           | ❌           |
| Embed user query (query-time)     | ❌           | ✅           |
| Similarity search in Supabase     | ❌           | ✅           |
| Build LLM prompt with context     | ❌           | ✅           |
| Call LLM and return response      | ❌           | ✅           |

> **Key insight:** Both folders use the same embedding model (e.g. BAAI/bge-m3).
> But this folder embeds *documents* once at ingest time.
> `cookpal.rag` embeds *queries* at runtime, every time a user asks something.
> Supabase is the shared meeting point between the two.

---

## Folder Structure

```
cookpal-data-pipeline/
├── telegram_pipeline/
│   ├── bot.py              # Entry point — Telegram bot runner
│   ├── auth.py             # Login system: 5 users, unique passkeys, SHA-256
│   ├── downloader.py       # Download any file type from Telegram chat
│   ├── pipeline.py         # Trigger: downloaded file → core pipeline
│   └── config.py           # Authorized users, passkeys, env vars
│
├── gdrive/
│   ├── watcher.py          # Poll Google Drive folder every 60s for new files
│   ├── downloader.py       # Download files via Drive API (incl. Docs export)
│   └── pipeline.py         # Trigger: downloaded file → core pipeline
│
├── core/
│   ├── chunker.py          # Split text into 512-token chunks, 20% overlap
│   ├── embedder.py         # Generate vector embeddings (BAAI/bge-m3)
│   ├── upserter.py         # Upsert chunks + vectors into Supabase pgvector
│   └── dedup.py            # SHA-256 content hash deduplication
│
├── .env                    # Secrets — never commit this
├── requirements.txt
└── ARCHITECTURE.md         # This file
```

---

## Core Pipeline Flow (shared by both Telegram and Drive)

```
raw file (any type)
      │
      ▼
 [core/chunker.py]
      │  split into 512-token chunks
      │  with 20% overlap
      ▼
 [core/dedup.py]
      │  SHA-256 hash check
      │  skip if already in Supabase
      ▼
 [core/embedder.py]
      │  BAAI/bge-m3 → 1024-dim vector
      │  per chunk
      ▼
 [core/upserter.py]
      │  batch upsert to Supabase
      │  table: kb_documents
      ▼
   Supabase pgvector ✓
```

---

## Supabase Table Written by This Pipeline

```sql
-- Table: kb_documents
-- Written by: cookpal-data-pipeline
-- Read by:    cookpal.rag

create table kb_documents (
  id          bigserial primary key,
  content     text not null,          -- raw chunk text
  metadata    jsonb default '{}',     -- source, filename, uploader, doc_type, etc.
  embedding   vector(1024),           -- BAAI/bge-m3 output
  created_at  timestamptz default now()
);

create index kb_documents_embedding_idx
  on kb_documents using ivfflat (embedding vector_cosine_ops)
  with (lists = 100);
```

---

## Environment Variables Required

```env
# Telegram
TELEGRAM_BOT_TOKEN=

# Google Drive
GOOGLE_DRIVE_FOLDER_ID=

# Supabase (write access)
SUPABASE_URL=
SUPABASE_SERVICE_KEY=

# Embedding
HF_TOKEN=                        # or VOYAGE_API_KEY
EMBEDDING_MODEL=BAAI/bge-m3
EMBEDDING_DIMENSIONS=1024
```

---

## What This Folder Does NOT Do

- ❌ Does not expose any API endpoint
- ❌ Does not handle user queries
- ❌ Does not call any LLM
- ❌ Does not read from Supabase (write-only)
- ❌ Does not know anything about how the AI uses the data
