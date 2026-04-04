"""
CookPal — Telegram Bot Entry Point
====================================
Entry point untuk Telegram bot.

Commands:
  /start          — Pesan welcome
  /login <passkey> — Login dengan passkey
  /logout         — Logout dari session
  /status         — Cek status login
  /help           — Bantuan

Supports:
  - Direct file upload (CSV, PDF, TXT, DOCX, JSON)
  - URL untuk di-scrape & ingest
"""

import asyncio
from loguru import logger
from telegram import Update
from telegram.ext import (
    ApplicationBuilder,
    CommandHandler,
    MessageHandler,
    filters,
    ContextTypes,
)

from telegram.config import TELEGRAM_BOT_TOKEN
from telegram import auth
from telegram.downloader import download_file, download_from_url, is_supported_file
from telegram.pipeline import run_pipeline


# ================================
# Command Handlers
# ================================

async def cmd_start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle /start command."""
    await update.message.reply_text(
        "🍳 *CookPal Data Pipeline Bot*\n\n"
        "Bot ini digunakan oleh tim internal untuk ingest data resep & nutrisi.\n\n"
        "Gunakan `/login <passkey>` untuk mulai.\n"
        "Ketik `/help` untuk bantuan.",
        parse_mode="Markdown",
    )


async def cmd_login(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle /login <passkey> command."""
    if not context.args:
        await update.message.reply_text("⚠️ Format: `/login <passkey>`", parse_mode="Markdown")
        return

    passkey = context.args[0]
    user_id = update.effective_user.id
    success, message = auth.login(user_id, passkey)
    await update.message.reply_text(message)


async def cmd_logout(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle /logout command."""
    user_id = update.effective_user.id
    success, message = auth.logout(user_id)
    await update.message.reply_text(message)


async def cmd_status(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle /status command."""
    user_id = update.effective_user.id
    if auth.is_logged_in(user_id):
        username = auth.get_session_user(user_id)
        await update.message.reply_text(f"✅ Logged in as: `{username}`", parse_mode="Markdown")
    else:
        await update.message.reply_text("❌ Belum login. Gunakan `/login <passkey>`", parse_mode="Markdown")


async def cmd_help(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle /help command."""
    await update.message.reply_text(
        "📖 *Panduan CookPal Data Pipeline Bot*\n\n"
        "*Commands:*\n"
        "/start — Pesan welcome\n"
        "/login `<passkey>` — Login\n"
        "/logout — Logout\n"
        "/status — Cek status login\n"
        "/help — Bantuan\n\n"
        "*Ingest Data:*\n"
        "• Kirim file langsung (CSV, PDF, TXT, DOCX, JSON)\n"
        "• Kirim URL untuk di-scrape\n\n"
        "⚠️ Harus login dulu sebelum ingest.",
        parse_mode="Markdown",
    )


# ================================
# File & URL Handlers
# ================================

async def handle_document(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle file upload dari user."""
    user_id = update.effective_user.id

    if not auth.is_logged_in(user_id):
        await update.message.reply_text("🔒 Login dulu dengan `/login <passkey>`", parse_mode="Markdown")
        return

    document = update.message.document
    file_name = document.file_name

    if not is_supported_file(file_name):
        await update.message.reply_text(f"⚠️ File `{file_name}` tidak didukung.\nFormat: CSV, PDF, TXT, DOCX, JSON")
        return

    await update.message.reply_text(f"📥 Downloading `{file_name}`...")

    # Download file
    tg_file = await context.bot.get_file(document.file_id)
    local_path = await download_file(tg_file.file_path, file_name, TELEGRAM_BOT_TOKEN)

    if not local_path:
        await update.message.reply_text(f"❌ Gagal download `{file_name}`")
        return

    # Run pipeline
    await update.message.reply_text(f"⚙️ Processing `{file_name}`...")
    result = await run_pipeline(local_path, source="telegram")

    # Report result
    status_emoji = "✅" if result["status"] == "success" else "❌"
    await update.message.reply_text(
        f"{status_emoji} *Pipeline Result*\n\n"
        f"File: `{file_name}`\n"
        f"Status: {result['status']}\n"
        f"Total chunks: {result['chunks_total']}\n"
        f"New: {result['chunks_new']}\n"
        f"Duplicate: {result['chunks_duplicate']}",
        parse_mode="Markdown",
    )


async def handle_url(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle URL yang dikirim user."""
    user_id = update.effective_user.id

    if not auth.is_logged_in(user_id):
        await update.message.reply_text("🔒 Login dulu dengan `/login <passkey>`", parse_mode="Markdown")
        return

    url = update.message.text.strip()
    await update.message.reply_text(f"📥 Downloading from URL...")

    local_path = await download_from_url(url)

    if not local_path:
        await update.message.reply_text(f"❌ Gagal download dari URL")
        return

    await update.message.reply_text(f"⚙️ Processing...")
    result = await run_pipeline(local_path, source="telegram")

    status_emoji = "✅" if result["status"] == "success" else "❌"
    await update.message.reply_text(
        f"{status_emoji} *Pipeline Result*\n\n"
        f"URL: `{url[:50]}...`\n"
        f"Status: {result['status']}\n"
        f"Total chunks: {result['chunks_total']}\n"
        f"New: {result['chunks_new']}\n"
        f"Duplicate: {result['chunks_duplicate']}",
        parse_mode="Markdown",
    )


# ================================
# Main
# ================================

def main():
    """Start the Telegram bot."""
    logger.info("🤖 Starting CookPal Data Pipeline Bot...")

    app = ApplicationBuilder().token(TELEGRAM_BOT_TOKEN).build()

    # Register command handlers
    app.add_handler(CommandHandler("start", cmd_start))
    app.add_handler(CommandHandler("login", cmd_login))
    app.add_handler(CommandHandler("logout", cmd_logout))
    app.add_handler(CommandHandler("status", cmd_status))
    app.add_handler(CommandHandler("help", cmd_help))

    # Register file & URL handlers
    app.add_handler(MessageHandler(filters.Document.ALL, handle_document))
    app.add_handler(MessageHandler(filters.Entity("url"), handle_url))

    logger.info("✅ Bot is running. Polling for messages...")
    app.run_polling()


if __name__ == "__main__":
    main()
