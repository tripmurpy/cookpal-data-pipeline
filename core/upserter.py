"""
CookPal — Supabase pgvector Upserter
======================================
Handles upsert of embedded chunks to Supabase pgvector.
Table: kb_documents
"""

import os
from loguru import logger
from dotenv import load_dotenv
from supabase import create_client, Client

load_dotenv()

SUPABASE_URL = os.getenv("SUPABASE_URL", "")
SUPABASE_SERVICE_ROLE_KEY = os.getenv("SUPABASE_SERVICE_ROLE_KEY", "")

# Supabase client singleton
_client: Client | None = None


def get_client() -> Client:
    """Get or create Supabase client."""
    global _client
    if _client is None:
        _client = create_client(SUPABASE_URL, SUPABASE_SERVICE_ROLE_KEY)
    return _client


async def upsert_to_supabase(
    chunks: list[dict],
    source: str = "telegram",
    table: str = "kb_documents",
) -> dict:
    """
    Upsert embedded chunks ke Supabase pgvector.

    Args:
        chunks: List of chunks with "content", "embedding", "content_hash", "metadata"
        source: Source identifier ("telegram" or "gdrive")
        table: Target table name

    Returns:
        Dict with upsert result stats
    """
    client = get_client()
    inserted = 0
    errors = 0

    for chunk in chunks:
        try:
            source_file = chunk.get("metadata", {}).get("source_file", "")

            row = {
                "title": source_file,
                "source": source,
                "doc_type": "article",
                "chunk_text": chunk["content"],
                "embedding": chunk["embedding"],
                "content_hash": chunk.get("content_hash", ""),
                "metadata": {
                    "source_file": source_file,
                    "chunk_index": chunk.get("metadata", {}).get("chunk_index", 0),
                    "token_count": chunk.get("metadata", {}).get("token_count", 0),
                    "ingested_via": source,
                },
            }

            client.table(table).upsert(
                row,
                on_conflict="content_hash",
            ).execute()

            inserted += 1

        except Exception as e:
            errors += 1
            logger.error(f"❌ Upsert failed for chunk {chunk.get('metadata', {}).get('chunk_index', '?')}: {e}")

    result = {
        "inserted": inserted,
        "errors": errors,
        "total": len(chunks),
    }

    logger.info(f"📤 Upsert complete: {inserted}/{len(chunks)} chunks (errors: {errors})")
    return result
