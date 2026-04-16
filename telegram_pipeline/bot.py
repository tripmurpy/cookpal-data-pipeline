"""
CookPal — Telegram Bot Entry Point
====================================
Internal data pipeline bot for the CookPal team.

Commands:
  /start          — Welcome message
  /login <passkey> — Login to start uploading
  /logout         — End session
  /status         — Check login status
  /liatdata       — Show latest 25 ingested documents
  /help           — Usage guide

Supports:
  - Direct file upload (CSV, PDF, TXT, DOCX, JSON)
  - URL scrape & ingest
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

from telegram_pipeline.config import TELEGRAM_BOT_TOKEN, SUPABASE_URL, SUPABASE_SERVICE_ROLE_KEY
from telegram_pipeline import auth
from telegram_pipeline.downloader import download_file, download_from_url, is_supported_file
from telegram_pipeline.pipeline import run_pipeline


# ================================
# Command Handlers
# ================================

async def cmd_start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle /start — clean welcome message."""
    user_name = update.effective_user.first_name or "there"
    await update.message.reply_text(
        f"👋 Hi {user_name}!\n"
        f"\n"
        f"🍳 *CookPal Data Pipeline*\n"
        f"Bot internal untuk ingest data resep & nutrisi ke database.\n"
        f"\n"
        f"━━━━━━━━━━━━━━━━━━━━\n"
        f"🔑  `/login <passkey>`  — Masuk\n"
        f"📎  Kirim file  — CSV, PDF, TXT, DOCX, JSON\n"
        f"🔗  Kirim URL   — Auto-scrape & ingest\n"
        f"📊  `/liatdata`  — Lihat 25 data terakhir\n"
        f"━━━━━━━━━━━━━━━━━━━━\n"
        f"\n"
        f"Ketik `/help` untuk info lengkap.",
        parse_mode="Markdown",
    )


async def cmd_login(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle /login <passkey> — professional login flow."""
    if not context.args:
        await update.message.reply_text(
            "🔐 *Login Required*\n"
            "\n"
            "Format:\n"
            "`/login YOUR-PASSKEY`\n"
            "\n"
            "Hubungi admin jika belum punya passkey.",
            parse_mode="Markdown",
        )
        return

    passkey = context.args[0]
    user_id = update.effective_user.id

    # Delete the user's message containing the passkey for security
    try:
        await update.message.delete()
    except Exception:
        pass  # May fail if bot doesn't have delete permission

    success, message = auth.login(user_id, passkey)

    if success:
        username = auth.get_session_user(user_id)
        await context.bot.send_message(
            chat_id=update.effective_chat.id,
            text=(
                f"✅ *Login Berhasil*\n"
                f"\n"
                f"👤 User: `{username}`\n"
                f"\n"
                f"Kamu siap ingest data.\n"
                f"Kirim file atau URL untuk mulai."
            ),
            parse_mode="Markdown",
        )
    else:
        await context.bot.send_message(
            chat_id=update.effective_chat.id,
            text=message,
        )


async def cmd_logout(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle /logout command."""
    user_id = update.effective_user.id
    success, message = auth.logout(user_id)
    await update.message.reply_text(message)


async def cmd_status(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle /status — check login status."""
    user_id = update.effective_user.id
    if auth.is_logged_in(user_id):
        username = auth.get_session_user(user_id)
        await update.message.reply_text(
            f"🟢 *Session Active*\n"
            f"\n"
            f"👤 User: `{username}`\n"
            f"📎 Kirim file atau URL untuk ingest.",
            parse_mode="Markdown",
        )
    else:
        await update.message.reply_text(
            "🔴 *Not Logged In*\n"
            "\n"
            "Gunakan `/login <passkey>` untuk masuk.",
            parse_mode="Markdown",
        )


async def cmd_help(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle /help — usage guide."""
    await update.message.reply_text(
        "📖 *CookPal Data Pipeline — Help*\n"
        "\n"
        "*Commands:*\n"
        "├ /start — Welcome\n"
        "├ /login `<passkey>` — Login\n"
        "├ /logout — Logout\n"
        "├ /status — Cek session\n"
        "├ /liatdata — 25 data terakhir\n"
        "└ /help — Halaman ini\n"
        "\n"
        "*Cara Ingest:*\n"
        "1️⃣ Login dulu dengan passkey\n"
        "2️⃣ Kirim file (CSV, PDF, TXT, DOCX, JSON)\n"
        "   atau kirim URL untuk di-scrape\n"
        "3️⃣ Bot akan otomatis proses & simpan ke database\n"
        "\n"
        "*Pipeline:*\n"
        "File → Chunking → Dedup → Embedding → Supabase",
        parse_mode="Markdown",
    )


async def cmd_liatdata(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle /liatdata — show top 25 recently ingested documents."""
    user_id = update.effective_user.id

    if not auth.is_logged_in(user_id):
        await update.message.reply_text(
            "🔒 Login dulu dengan `/login <passkey>`",
            parse_mode="Markdown",
        )
        return

    await update.message.reply_text("🔍 Mengambil data...")

    try:
        from supabase import create_client
        client = create_client(SUPABASE_URL, SUPABASE_SERVICE_ROLE_KEY)

        # Query top 25 unique titles, ordered by newest
        response = (
            client.table("kb_documents")
            .select("title, source, created_at")
            .order("created_at", desc=True)
            .limit(100)
            .execute()
        )

        if not response.data:
            await update.message.reply_text("📭 Belum ada data yang diingest.")
            return

        # Deduplicate by title, keep latest entry for each
        seen_titles = set()
        unique_docs = []
        for row in response.data:
            title = row.get("title", "Untitled")
            if title not in seen_titles:
                seen_titles.add(title)
                unique_docs.append(row)
            if len(unique_docs) >= 25:
                break

        # Count total chunks per title
        all_data = (
            client.table("kb_documents")
            .select("title", count="exact")
            .execute()
        )
        total_chunks = all_data.count or len(all_data.data)

        # Format the list
        lines = [
            f"📊 *Data Terakhir* (Top {len(unique_docs)})\n"
            f"Total chunks di database: `{total_chunks}`\n"
        ]

        for i, doc in enumerate(unique_docs, 1):
            title = doc.get("title", "Untitled")
            source = doc.get("source", "-")
            created = doc.get("created_at", "")[:10]  # date only

            source_icon = "🤖" if source == "telegram" else "📁" if source == "gdrive" else "📄"

            # Truncate long titles
            display_title = title if len(title) <= 35 else title[:32] + "..."

            lines.append(f"`{i:>2}.` {source_icon} {display_title}  `{created}`")

        await update.message.reply_text(
            "\n".join(lines),
            parse_mode="Markdown",
        )

    except Exception as e:
        logger.error(f"❌ /liatdata error: {e}")
        await update.message.reply_text(f"❌ Gagal mengambil data: `{e}`", parse_mode="Markdown")


# ================================
# File & URL Handlers
# ================================

async def handle_document(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle file upload dari user."""
    user_id = update.effective_user.id

    if not auth.is_logged_in(user_id):
        await update.message.reply_text(
            "🔒 Login dulu dengan `/login <passkey>`",
            parse_mode="Markdown",
        )
        return

    document = update.message.document
    file_name = document.file_name

    if not is_supported_file(file_name):
        await update.message.reply_text(
            f"⚠️ `{file_name}` tidak didukung.\n"
            f"Format: CSV, PDF, TXT, DOCX, JSON",
            parse_mode="Markdown",
        )
        return

    status_msg = await update.message.reply_text(f"📥 Downloading `{file_name}`...", parse_mode="Markdown")

    # Download file
    tg_file = await context.bot.get_file(document.file_id)
    local_path = await download_file(tg_file.file_path, file_name, TELEGRAM_BOT_TOKEN)

    if not local_path:
        await status_msg.edit_text(f"❌ Download gagal: `{file_name}`", parse_mode="Markdown")
        return

    # Run pipeline
    await status_msg.edit_text(f"⚙️ Processing `{file_name}`...", parse_mode="Markdown")
    result = await run_pipeline(local_path, source="telegram")

    # Report result
    if result["status"] == "success":
        await status_msg.edit_text(
            f"✅ *Ingest Berhasil*\n"
            f"\n"
            f"📄 File: `{file_name}`\n"
            f"📦 Total chunks: `{result['chunks_total']}`\n"
            f"🆕 New: `{result['chunks_new']}`\n"
            f"♻️ Duplicate: `{result['chunks_duplicate']}`",
            parse_mode="Markdown",
        )
    else:
        errors = "\n".join(result.get("errors", [])) or "Unknown error"
        await status_msg.edit_text(
            f"❌ *Ingest Gagal*\n"
            f"\n"
            f"📄 File: `{file_name}`\n"
            f"Status: `{result['status']}`\n"
            f"Error: `{errors[:200]}`",
            parse_mode="Markdown",
        )


async def handle_url(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle URL yang dikirim user."""
    user_id = update.effective_user.id

    if not auth.is_logged_in(user_id):
        await update.message.reply_text(
            "🔒 Login dulu dengan `/login <passkey>`",
            parse_mode="Markdown",
        )
        return

    url = update.message.text.strip()
    status_msg = await update.message.reply_text("📥 Downloading from URL...", parse_mode="Markdown")

    local_path = await download_from_url(url)

    if not local_path:
        await status_msg.edit_text("❌ Gagal download dari URL", parse_mode="Markdown")
        return

    await status_msg.edit_text("⚙️ Processing...", parse_mode="Markdown")
    result = await run_pipeline(local_path, source="telegram")

    if result["status"] == "success":
        await status_msg.edit_text(
            f"✅ *Ingest Berhasil*\n"
            f"\n"
            f"🔗 URL: `{url[:50]}...`\n"
            f"📦 Total chunks: `{result['chunks_total']}`\n"
            f"🆕 New: `{result['chunks_new']}`\n"
            f"♻️ Duplicate: `{result['chunks_duplicate']}`",
            parse_mode="Markdown",
        )
    else:
        await status_msg.edit_text(
            f"❌ *Ingest Gagal*\n"
            f"\n"
            f"🔗 URL: `{url[:50]}...`\n"
            f"Status: `{result['status']}`",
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
    app.add_handler(CommandHandler("liatdata", cmd_liatdata))
    app.add_handler(CommandHandler("help", cmd_help))

    # Register file & URL handlers
    app.add_handler(MessageHandler(filters.Document.ALL, handle_document))
    app.add_handler(MessageHandler(filters.Entity("url"), handle_url))

    logger.info("✅ Bot is running. Polling for messages...")
    app.run_polling()


if __name__ == "__main__":
    main()
