"""
CookPal — Google Drive Ingestion Pipeline
============================================
Main watcher loop.
Otomatis watch folder Google Drive → download → chunking → Supabase.

Usage:
    python -m gdrive.pipeline
"""

import os
import asyncio
import time
from loguru import logger
from dotenv import load_dotenv

from gdrive.watcher import get_drive_service, load_state, list_new_files, mark_processed
from gdrive.downloader import download_from_drive
from telegram_pipeline.pipeline import run_pipeline

load_dotenv()

GDRIVE_FOLDER_ID = os.getenv("GDRIVE_FOLDER_ID", "")
GDRIVE_CREDENTIALS_PATH = os.getenv("GDRIVE_CREDENTIALS_PATH", "gdrive/credentials.json")
POLL_INTERVAL_SECONDS = 60  # Check setiap 60 detik


async def process_new_files(service, folder_id: str):
    """
    Check dan proses file baru dari Google Drive.
    
    Flow:
        List new files → Download → Run pipeline (chunk → embed → upsert)
    """
    state = load_state()
    new_files = list_new_files(service, folder_id, state)

    if not new_files:
        logger.debug("📂 No new files found.")
        return

    logger.info(f"📂 Found {len(new_files)} new file(s)")

    for file_meta in new_files:
        file_name = file_meta["name"]
        logger.info(f"📄 Processing: {file_name}")

        # Download
        local_path = await download_from_drive(service, file_meta)
        if not local_path:
            logger.warning(f"⚠️ Skipped: {file_name} (download failed)")
            continue

        # Run ingestion pipeline
        result = await run_pipeline(local_path, source="gdrive")
        logger.info(
            f"📊 Result for {file_name}: "
            f"status={result['status']}, "
            f"chunks={result['chunks_total']}, "
            f"new={result['chunks_new']}, "
            f"dup={result['chunks_duplicate']}"
        )

        # Mark as processed
        mark_processed(state, file_meta["id"])


async def main():
    """Main watcher loop — poll Google Drive folder terus-menerus."""
    logger.info("📁 Starting Google Drive Watcher...")
    logger.info(f"📂 Watching folder: {GDRIVE_FOLDER_ID}")
    logger.info(f"⏱️ Poll interval: {POLL_INTERVAL_SECONDS}s")

    if not GDRIVE_FOLDER_ID:
        logger.error("❌ GDRIVE_FOLDER_ID not set in .env")
        return

    service = get_drive_service(GDRIVE_CREDENTIALS_PATH)

    while True:
        try:
            await process_new_files(service, GDRIVE_FOLDER_ID)
        except Exception as e:
            logger.error(f"❌ Watcher error: {e}")

        await asyncio.sleep(POLL_INTERVAL_SECONDS)


if __name__ == "__main__":
    asyncio.run(main())
