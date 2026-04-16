"""
CookPal — Telegram Ingestion Pipeline
=======================================
Bridge antara Telegram bot dan core modules.
Trigger chunking → embedding → upsert ke Supabase.
"""

from loguru import logger
from core.chunker import chunk_document
from core.embedder import embed_chunks
from core.upserter import upsert_to_supabase
from core.dedup import is_duplicate, compute_hash


async def run_pipeline(file_path: str, source: str = "telegram") -> dict:
    """
    Jalankan full ingestion pipeline untuk satu file.
    
    Flow:
        File → Chunking (512 tok, 20% overlap)
            → Dedup check (SHA-256)
            → Embedding (BAAI/bge-m3)
            → Upsert ke Supabase pgvector
    
    Args:
        file_path: Path ke file yang sudah didownload
        source: Sumber file ("telegram" atau "gdrive")
        
    Returns:
        Dict dengan status dan statistik ingestion.
    """
    result = {
        "file": file_path,
        "source": source,
        "status": "pending",
        "chunks_total": 0,
        "chunks_new": 0,
        "chunks_duplicate": 0,
        "errors": [],
    }

    try:
        # Step 1: Chunking
        logger.info(f"📄 Chunking: {file_path}")
        chunks = chunk_document(file_path)
        result["chunks_total"] = len(chunks)

        if not chunks:
            result["status"] = "empty"
            logger.warning(f"⚠️ No chunks generated from: {file_path}")
            return result

        # Step 2: Deduplication
        logger.info(f"🔍 Dedup check: {len(chunks)} chunks")
        new_chunks = []
        for chunk in chunks:
            content_hash = compute_hash(chunk["content"])
            if not is_duplicate(content_hash):
                chunk["content_hash"] = content_hash
                new_chunks.append(chunk)
            else:
                result["chunks_duplicate"] += 1

        result["chunks_new"] = len(new_chunks)

        if not new_chunks:
            result["status"] = "all_duplicate"
            logger.info(f"♻️ All chunks are duplicates: {file_path}")
            return result

        # Step 3 & 4: Process in Batches (Embedding & Upserting)
        batch_size = 250  # Proses per 250 chunk agar tidak terlalu berat dan progress terlihat berjalan
        total_batches = (len(new_chunks) + batch_size - 1) // batch_size
        total_upserted = 0
        
        logger.info(f"⚙️ Memulai proses Batching (Total: {len(new_chunks)} chunks, Max Batch Size: {batch_size})")

        for i in range(0, len(new_chunks), batch_size):
            batch = new_chunks[i:i+batch_size]
            batch_num = (i // batch_size) + 1
            logger.info(f"🔄 [Batch {batch_num}/{total_batches}] Memproses {len(batch)} chunks...")
            
            # Embedding batch
            embedded_batch = await embed_chunks(batch)
            
            # Upsert batch to Supabase
            upsert_result = await upsert_to_supabase(embedded_batch, source=source)
            total_upserted += len(embedded_batch)

        result["status"] = "success"
        logger.info(f"✅ Pipeline complete: {file_path} — {total_upserted} chunks ingested")

    except Exception as e:
        result["status"] = "error"
        result["errors"].append(str(e))
        logger.error(f"❌ Pipeline error for {file_path}: {e}")

    return result
