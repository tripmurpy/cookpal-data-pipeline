"""
CookPal — Document Chunker
============================
Chunking strategy: 512 tokens with 20% overlap.

Splits documents into chunks optimized for embedding & retrieval.
Supports: TXT, CSV, PDF, DOCX, JSON.
"""

import os
import tiktoken
from loguru import logger

# Tokenizer untuk menghitung token count
_tokenizer = tiktoken.get_encoding("cl100k_base")

# Chunking config
CHUNK_SIZE = 512        # tokens per chunk
OVERLAP_RATIO = 0.20    # 20% overlap
OVERLAP_TOKENS = int(CHUNK_SIZE * OVERLAP_RATIO)  # ~102 tokens overlap


def _read_file(file_path: str) -> str:
    """
    Baca isi file berdasarkan extension.
    
    Supports: .txt, .csv, .json, .pdf, .docx
    """
    ext = os.path.splitext(file_path)[1].lower()

    if ext in [".txt", ".csv", ".json"]:
        with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
            return f.read()

    elif ext == ".pdf":
        try:
            from pypdf import PdfReader
            reader = PdfReader(file_path)
            text = ""
            for page in reader.pages:
                text += page.extract_text() or ""
            return text
        except ImportError:
            logger.error("❌ pypdf not installed. Run: pip install pypdf")
            return ""

    elif ext == ".docx":
        try:
            from docx import Document
            doc = Document(file_path)
            return "\n".join([p.text for p in doc.paragraphs])
        except ImportError:
            logger.error("❌ python-docx not installed. Run: pip install python-docx")
            return ""

    else:
        logger.warning(f"⚠️ Unsupported file type: {ext}")
        return ""


def _tokenize(text: str) -> list[int]:
    """Convert text ke token IDs."""
    return _tokenizer.encode(text)


def _detokenize(tokens: list[int]) -> str:
    """Convert token IDs kembali ke text."""
    return _tokenizer.decode(tokens)


def chunk_document(file_path: str) -> list[dict]:
    """
    Chunk dokumen dengan strategi 512 tokens, 20% overlap.
    
    Args:
        file_path: Path ke file yang akan di-chunk
        
    Returns:
        List of dicts: [{"content": str, "metadata": dict}, ...]
    """
    text = _read_file(file_path)

    if not text.strip():
        logger.warning(f"⚠️ Empty content from: {file_path}")
        return []

    tokens = _tokenize(text)
    total_tokens = len(tokens)
    file_name = os.path.basename(file_path)

    chunks = []
    start = 0
    chunk_index = 0

    while start < total_tokens:
        end = min(start + CHUNK_SIZE, total_tokens)
        chunk_tokens = tokens[start:end]
        chunk_text = _detokenize(chunk_tokens)

        chunks.append({
            "content": chunk_text.strip(),
            "metadata": {
                "source_file": file_name,
                "chunk_index": chunk_index,
                "token_count": len(chunk_tokens),
                "start_token": start,
                "end_token": end,
            },
        })

        # Move forward with overlap
        start += CHUNK_SIZE - OVERLAP_TOKENS
        chunk_index += 1

    logger.info(
        f"📄 Chunked {file_name}: {total_tokens} tokens → {len(chunks)} chunks "
        f"(size={CHUNK_SIZE}, overlap={OVERLAP_TOKENS})"
    )

    return chunks
