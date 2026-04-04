"""
CookPal — Embedding Generator
================================
Supports local BAAI/bge-m3 embeddings.
Default: BAAI/bge-m3 (1024 dimensions).

Generates vector embeddings for document chunks.
"""

from loguru import logger

# Global model instance
_model = None

def _get_model():
    """Lazy load the sentence-transformer model."""
    global _model
    if _model is None:
        try:
            from sentence_transformers import SentenceTransformer
            logger.info("⏳ Loading BAAI/bge-m3 model...")
            # We use BAAI/bge-m3 which handles multiple languages and long contexts well
            _model = SentenceTransformer("BAAI/bge-m3")
            logger.info("✅ Model loaded successfully")
        except ImportError:
            logger.error("❌ sentence-transformers not installed. Run: pip install sentence-transformers torch")
            raise
    return _model


async def embed_chunks(chunks: list[dict]) -> list[dict]:
    """
    Generate embeddings untuk list of chunks menggunakan BAAI/bge-m3.
    
    Args:
        chunks: List of {"content": str, "metadata": dict, "content_hash": str}
        
    Returns:
        Same list with added "embedding" key containing the vector.
    """
    if not chunks:
        return []
        
    try:
        model = _get_model()
        texts = [chunk["content"] for chunk in chunks]

        # Generate embeddings directly (handles batching internally if needed)
        # normalize_embeddings=True to return unit-length vectors (good for cosine similarity)
        embeddings = model.encode(texts, normalize_embeddings=True, show_progress_bar=False)

        # Attach embeddings to chunks
        for chunk, embedding in zip(chunks, embeddings):
            # Convert numpy array to list for JSON serialization (Supabase)
            chunk["embedding"] = embedding.tolist()

        logger.info(f"🧠 Embedded {len(chunks)} chunks using BAAI/bge-m3 (dim={len(embeddings[0])})")
        return chunks

    except Exception as e:
        logger.error(f"❌ Embedding failed: {e}")
        raise
