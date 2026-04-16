"""
CookPal — Telegram Authentication
==================================
Login & passkey authentication system.
Bot menggunakan passkey unik per user.
Setiap user memiliki passkey berbeda yang di-hash dengan SHA-256.
Session disimpan in-memory selama bot berjalan.
"""

import hashlib
from telegram_pipeline.config import AUTHORIZED_USERS


# In-memory session store: { telegram_user_id: username }
_active_sessions: dict[int, str] = {}


def hash_passkey(passkey: str) -> str:
    """Hash passkey dengan SHA-256."""
    return hashlib.sha256(passkey.encode()).hexdigest()


def authenticate(passkey: str) -> str | None:
    """
    Validasi passkey terhadap daftar user yang diizinkan.
    
    Returns:
        Username jika valid, None jika tidak valid.
    """
    hashed = hash_passkey(passkey)
    for user_key, user_data in AUTHORIZED_USERS.items():
        if user_data["passkey_hash"] == hashed:
            return user_key
    return None


def login(telegram_user_id: int, passkey: str) -> tuple[bool, str]:
    """
    Login user dengan passkey.
    
    Returns:
        (success, message)
    """
    if telegram_user_id in _active_sessions:
        return False, "⚠️ Kamu sudah login. Gunakan /logout dulu."

    username = authenticate(passkey)
    if username is None:
        return False, "❌ Passkey tidak valid. Coba lagi."

    _active_sessions[telegram_user_id] = username
    return True, f"✅ Login berhasil! Selamat datang, {username}."


def logout(telegram_user_id: int) -> tuple[bool, str]:
    """
    Logout user dari session.
    
    Returns:
        (success, message)
    """
    if telegram_user_id not in _active_sessions:
        return False, "⚠️ Kamu belum login."

    username = _active_sessions.pop(telegram_user_id)
    return True, f"👋 Logout berhasil. Sampai jumpa, {username}!"


def is_logged_in(telegram_user_id: int) -> bool:
    """Check apakah user sudah login."""
    return telegram_user_id in _active_sessions


def get_session_user(telegram_user_id: int) -> str | None:
    """Get username dari session aktif."""
    return _active_sessions.get(telegram_user_id)
