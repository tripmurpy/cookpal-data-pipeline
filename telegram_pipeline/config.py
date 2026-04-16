"""
CookPal — Telegram Pipeline Configuration
==========================================
Stores user lists, passkeys, and environment variables.
All secrets are loaded from .env — never hardcode passkeys here.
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


# ================================
# Authorized Users & Passkeys
# ================================
# Passkeys are loaded from .env and hashed at startup.
# Never store plaintext passkeys in source code.

def _hash(passkey: str) -> str:
    """Hash passkey dengan SHA-256."""
    return hashlib.sha256(passkey.encode()).hexdigest()


def _build_users() -> dict:
    """Build authorized users dict from env vars."""
    user_map = {
        "admin":        ("@cookpal_admin",  os.getenv("PASSKEY_ADMIN", "")),
        "data_team_1":  ("@data_team_1",    os.getenv("PASSKEY_DATA1", "")),
        "data_team_2":  ("@data_team_2",    os.getenv("PASSKEY_DATA2", "")),
        "content_lead": ("@content_lead",   os.getenv("PASSKEY_CONTENT", "")),
        "dev_internal":  ("@dev_internal",   os.getenv("PASSKEY_DEV", "")),
    }

    users = {}
    for key, (username, passkey) in user_map.items():
        if passkey:  # skip entries with empty passkeys
            users[key] = {
                "username": username,
                "passkey_hash": _hash(passkey),
            }
    return users


AUTHORIZED_USERS = _build_users()

# Supported file types
SUPPORTED_EXTENSIONS = [".csv", ".pdf", ".txt", ".docx", ".json"]

# Temp download directory
DOWNLOAD_DIR = os.path.join(os.path.dirname(__file__), "..", "data", "downloads")
os.makedirs(DOWNLOAD_DIR, exist_ok=True)
