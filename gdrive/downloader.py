"""
CookPal — Google Drive Downloader
===================================
Download file dari Google Drive ke lokal untuk diproses.
"""

import os
import io
from loguru import logger
from googleapiclient.http import MediaIoBaseDownload

from telegram_pipeline.config import DOWNLOAD_DIR


async def download_from_drive(service, file_metadata: dict) -> str | None:
    """
    Download file dari Google Drive.
    
    Args:
        service: Google Drive API service
        file_metadata: Dict berisi file id, name, mimeType
        
    Returns:
        Path lokal file yang sudah didownload, atau None jika gagal.
    """
    try:
        file_id = file_metadata["id"]
        file_name = file_metadata["name"]

        local_path = os.path.join(DOWNLOAD_DIR, f"gdrive_{file_name}")

        request = service.files().get_media(fileId=file_id)
        fh = io.FileIO(local_path, "wb")
        downloader = MediaIoBaseDownload(fh, request)

        done = False
        while not done:
            status, done = downloader.next_chunk()
            if status:
                logger.info(f"📥 Download {file_name}: {int(status.progress() * 100)}%")

        fh.close()
        logger.info(f"✅ Downloaded: {file_name} → {local_path}")
        return local_path

    except Exception as e:
        logger.error(f"❌ Download failed for {file_metadata.get('name', 'unknown')}: {e}")
        return None
