"""
CookPal — Telegram File Downloader
====================================
Handles file downloads from Telegram messages.
Supports: CSV, PDF, TXT, DOCX, JSON, and URLs.
"""

import os
import httpx
from loguru import logger
from telegram_pipeline.config import DOWNLOAD_DIR, SUPPORTED_EXTENSIONS


async def download_file(file_path: str, file_name: str, bot_token: str) -> str | None:
    """
    Download file dari Telegram server.
    
    Args:
        file_path: Path file di Telegram server
        file_name: Nama file original
        bot_token: Bot token untuk autentikasi
        
    Returns:
        Path lokal file yang sudah didownload, atau None jika gagal.
    """
    try:
        # Check if file_path is already a full URL (python-telegram-bot >= 20.0)
        if file_path.startswith("http"):
            url = file_path
        else:
            url = f"https://api.telegram.org/file/bot{bot_token}/{file_path}"
        
        local_path = os.path.join(DOWNLOAD_DIR, file_name)

        async with httpx.AsyncClient() as client:
            response = await client.get(url)
            response.raise_for_status()

            with open(local_path, "wb") as f:
                f.write(response.content)

        logger.info(f"✅ Downloaded: {file_name} → {local_path}")
        return local_path

    except Exception as e:
        logger.error(f"❌ Download failed for {file_name}: {e}")
        return None


async def download_from_url(url: str) -> str | None:
    """
    Download content dari URL yang dikirim user.
    
    Args:
        url: URL yang dikirim user di chat
        
    Returns:
        Path lokal file yang sudah didownload, atau None jika gagal.
    """
    try:
        async with httpx.AsyncClient(follow_redirects=True) as client:
            response = await client.get(url)
            response.raise_for_status()

            # Tentukan nama file dari URL
            file_name = url.split("/")[-1].split("?")[0]
            if not file_name:
                file_name = "downloaded_content.txt"

            local_path = os.path.join(DOWNLOAD_DIR, file_name)

            with open(local_path, "wb") as f:
                f.write(response.content)

        logger.info(f"✅ Downloaded from URL: {url} → {local_path}")
        return local_path

    except Exception as e:
        logger.error(f"❌ URL download failed for {url}: {e}")
        return None


def is_supported_file(file_name: str) -> bool:
    """Check apakah file extension didukung."""
    ext = os.path.splitext(file_name)[1].lower()
    return ext in SUPPORTED_EXTENSIONS
