"""
CookPal — Google Drive Watcher
================================
Google Drive Watch API listener.
Monitors target folder for new files and triggers ingestion.

Setup:
  1. Buat Service Account di Google Cloud Console
  2. Enable Google Drive API
  3. Download JSON credentials → simpan sebagai gdrive/credentials.json
  4. Share folder target ke email service account
"""

import os
import json
import time
from loguru import logger
from google.oauth2 import service_account
from googleapiclient.discovery import build

from telegram_pipeline.config import (
    SUPABASE_URL,
    SUPABASE_SERVICE_ROLE_KEY,
)

# State file untuk track file yang sudah diproses
STATE_FILE = os.path.join(os.path.dirname(__file__), ".watcher_state.json")


def get_drive_service(credentials_path: str = "gdrive/credentials.json"):
    """
    Inisialisasi Google Drive API service.
    
    Args:
        credentials_path: Path ke file credentials JSON
        
    Returns:
        Google Drive API service instance
    """
    SCOPES = ["https://www.googleapis.com/auth/drive.readonly"]
    credentials = service_account.Credentials.from_service_account_file(
        credentials_path, scopes=SCOPES
    )
    service = build("drive", "v3", credentials=credentials)
    return service


def load_state() -> dict:
    """Load state dari file (track processed files)."""
    if os.path.exists(STATE_FILE):
        with open(STATE_FILE, "r") as f:
            return json.load(f)
    return {"processed_files": []}


def save_state(state: dict):
    """Save state ke file."""
    with open(STATE_FILE, "w") as f:
        json.dump(state, f, indent=2)


def list_new_files(service, folder_id: str, state: dict) -> list:
    """
    List file baru di folder target yang belum diproses.
    
    Args:
        service: Google Drive API service
        folder_id: ID folder Google Drive yang dimonitor
        state: State dict berisi list file yang sudah diproses
        
    Returns:
        List of new file metadata dicts
    """
    try:
        query = f"'{folder_id}' in parents and trashed = false"
        results = service.files().list(
            q=query,
            fields="files(id, name, mimeType, createdTime, size)",
            orderBy="createdTime desc",
            pageSize=100,
        ).execute()

        all_files = results.get("files", [])
        processed_ids = set(state.get("processed_files", []))

        new_files = [f for f in all_files if f["id"] not in processed_ids]
        return new_files

    except Exception as e:
        logger.error(f"❌ Failed to list files: {e}")
        return []


def mark_processed(state: dict, file_id: str):
    """Tandai file sebagai sudah diproses."""
    if file_id not in state["processed_files"]:
        state["processed_files"].append(file_id)
    save_state(state)
