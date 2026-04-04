"""
CookPal — Telegram Pipeline Configuration
==========================================
Stores user lists, passkeys, and environment variables.
"""

import os
import hashlib
from dotenv import load_dotenv

load_dotenv()

# ================================
# Environment Variables
# ================================
TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN", "")
SUPABASE_URL = os.getenv("SUPABASE_URL", "")
SUPABASE_SERVICE_ROLE_KEY = os.getenv("SUPABASE_SERVICE_ROLE_KEY", "")
# Embedding model
# We are using local BAAI/bge-m3 which does not require an API key


# ================================
# Authorized Users & Passkeys
# ================================
# Setiap user memiliki passkey unik yang di-hash SHA-256
# Passkey contoh — GANTI di production!

def _hash(passkey: str) -> str:
    """Hash passkey dengan SHA-256."""
    return hashlib.sha256(passkey.encode()).hexdigest()


# 5 user yang diizinkan
AUTHORIZED_USERS = {
    "admin": {
        "username": "@cookpal_admin",
        "passkey_hash": _hash("CP-ADMIN-2025-XK9M"),
    },
    "data_team_1": {
        "username": "@data_team_1",
        "passkey_hash": _hash("CP-DATA1-2025-PL3N"),
    },
    "data_team_2": {
        "username": "@data_team_2",
        "passkey_hash": _hash("CP-DATA2-2025-QR7V"),
    },
    "content_lead": {
        "username": "@content_lead",
        "passkey_hash": _hash("CP-CONT-2025-WZ4J"),
    },
    "dev_internal": {
        "username": "@dev_internal",
        "passkey_hash": _hash("CP-DEV-2025-HB8F"),
    },
}

# Supported file types
SUPPORTED_EXTENSIONS = [".csv", ".pdf", ".txt", ".docx", ".json"]

# Temp download directory
DOWNLOAD_DIR = os.path.join(os.path.dirname(__file__), "..", "data", "downloads")
os.makedirs(DOWNLOAD_DIR, exist_ok=True)
