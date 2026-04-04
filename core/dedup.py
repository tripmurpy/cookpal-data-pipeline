"""
CookPal — SHA-256 Content Deduplication
=========================================
Prevents duplicate chunks from being ingested.
Uses SHA-256 hash of chunk content for fast comparison.
"""

import hashlib
from loguru import logger

# In-memory dedup cache (persisted across pipeline runs via session)
_seen_hashes: set[str] = set()


def compute_hash(content: str) -> str:
    """
    Compute SHA-256 hash dari chunk content.
    
    Args:
        content: Text content dari chunk
        
    Returns:
        Hex string SHA-256 hash
    """
    return hashlib.sha256(content.encode("utf-8")).hexdigest()


def is_duplicate(content_hash: str) -> bool:
    """
    Check apakah content sudah pernah diproses.
    
    Args:
        content_hash: SHA-256 hash dari content
        
    Returns:
        True jika duplicate, False jika baru
    """
    if content_hash in _seen_hashes:
        return True

    _seen_hashes.add(content_hash)
    return False


def get_cache_size() -> int:
    """Get jumlah hash di cache."""
    return len(_seen_hashes)


def clear_cache():
    """Clear dedup cache. Useful untuk fresh run."""
    _seen_hashes.clear()
    logger.info("🗑️ Dedup cache cleared")
