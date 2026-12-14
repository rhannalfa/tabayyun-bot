"""Alur utama Telegram Bot TabayyunBot (khusus pemeriksaan gambar)."""

import asyncio
from dataclasses import dataclass
import logging
import os
from pathlib import Path
import tempfile

from telegram import Update
from telegram.ext import (
    Application,
    CommandHandler,
    ContextTypes,
    MessageHandler,
    filters,
)

from config import load_settings
from detector import analyze
from forensic import (
    MediaContext,
    detect_media_kind,
    identify_image_context,
    metadata,
    sha256,
)
from news_crawler import crawl_news, format_news_results
from report import (
    format_context_answer,
    format_report,
    summarize_top_indication,
)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
# Jangan mencatat URL request httpx yang mengandung BOT_TOKEN
logging.getLogger("httpx").setLevel(logging.WARNING)
logger = logging.getLogger("tabayyun-bot")


@dataclass(frozen=True)
class MediaAnalysisResult:
    report_text: str
    search_query: str
    top_indication: str
    ocr_text: str


def extract_media_target(message) -> tuple[object | None, str | None, str]:
    """Mengambil objek gambar Telegram dan ekstensinya."""
    if message.photo:
        return message.photo[-1], "image", ".jpg"

    doc = message.document
    if doc:
        kind = detect_media_kind(doc.file_name or "file", doc.mime_type)
        ext = Path(doc.file_name or "").suffix or ".jpg"
        return doc, kind, ext

    return None, None, ""


async def start(update: Update, _context: ContextTypes.DEFAULT_TYPE) -> None:
    await update.message.reply_text(
        "Assalamu'alaikum. Saya TabayyunBot.\n\n"
        "Kirim foto atau screenshot/poster (disarankan sebagai File agar EXIF utuh), "
        "bot akan mengidentifikasi gambar + konteksnya lalu otomatis melakukan crawling berita terkait.\n"
        "Anda juga bisa menuliskan pertanyaan langsung di chat.\n\n"
        "Privasi: File gambar langsung dihapus dari server setelah dianalisis.\n"
        "Perintah: /help | /tentang"
    )


async def help_command(update: Update, _context: ContextTypes.DEFAULT_TYPE) -> None:
    await update.message.reply_text(
        "Panduan TabayyunBot:\n"
        "- Kirim foto atau dokumen gambar (JPG/PNG/WEBP, maks. 20 MB).\n"
        "- Tambahkan caption klaim, atau ketik pertanyaan setelah gambar dikirim.\n"
        "- Skor AI hanya indikasi awal, bukan vonis mutlak."
    )


async def about_command(update: Update, _context: ContextTypes.DEFAULT_TYPE) -> None:
    await update.message.reply_text(
        "TabayyunBot — Proyek ICT & Islam (Topik C)\n"
        "Landasan: QS. Al-Hujurat: 6 (tabayyun), Hifz al-Irdh (tidak melabeli tokoh & "
        "file tidak disimpan permanen), serta pencegahan fitnah dan namimah."
    )


def _process_media_sync(
    path: str,
    caption: str | None,
    image_model: str,
) -> MediaAnalysisResult:
    results = analyze(path, "image", image_model=image_model)
    meta_info = metadata(path, "image")
    digest = sha256(path)
    ctx: MediaContext = identify_image_context(path, caption)

    report_text = format_report(
        results=results,
        meta_info=meta_info,
        digest=digest,
        kind="image",
        context_summary=ctx.summary,
        is_likely_screenshot=ctx.is_likely_screenshot,
        hoax_cues_warning=ctx.hoax_cues_warning,
        poster_checklist=ctx.poster_checklist,
    )
    return MediaAnalysisResult(
        report_text=report_text,
        search_query=ctx.search_query,
        top_indication=summarize_top_indication(results),
        ocr_text=ctx.ocr_text,
    )


async def check_media(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    msg = update.message
    if not msg:
        return

    settings = context.bot_data.get("settings") or load_settings()
    media, kind, ext = extract_media_target(msg)

    if not media or kind != "image":
        await msg.reply_text(
            "Format tidak didukung. Kirim file gambar (foto atau dokumen JPG/PNG/WEBP)."
        )
        return

    if getattr(media, "file_size", None) and media.file_size > settings.max_file_bytes:
        max_mb = settings.max_file_bytes // (1024 * 1024)
        await msg.reply_text(f"Ukuran file melebihi batas maksimal {max_mb} MB.")
        return

    status_msg = await msg.reply_text("Sedang mengidentifikasi gambar dan konteksnya...")
    try:
        with tempfile.TemporaryDirectory(prefix="tabayyun_") as folder:
            target_path = os.path.join(folder, f"media{ext}")
            tg_file = await media.get_file()
            await tg_file.download_to_drive(target_path)

            analysis = await asyncio.to_thread(
                _process_media_sync,
                target_path,
                msg.caption,
                settings.image_model,
            )

        context.user_data["last_media"] = {
            "kind": "image",
            "top_indication": analysis.top_indication,
            "ocr_text": analysis.ocr_text,
        }

        await status_msg.edit_text(analysis.report_text)

        if analysis.search_query:
            articles = await asyncio.to_thread(crawl_news, analysis.search_query, 5)
            await msg.reply_text(format_news_results(analysis.search_query, articles))
        else:
            await msg.reply_text(
                "Gambar ini belum punya teks/caption konteks. "
                "Ketik pertanyaan atau konteks gambar ini agar saya carikan berita terkait."
            )
    except Exception:
        logger.exception("Gagal menganalisis gambar")
        await status_msg.edit_text(
            "Maaf, gambar tidak dapat dianalisis. Coba kirim ulang dengan format JPG/PNG/WEBP."
        )


async def handle_text(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Menjawab pertanyaan/konteks user terlebih dahulu, lalu melakukan crawling berita otomatis."""
    msg = update.message
    if not msg or not msg.text:
        return

    user_text = msg.text.strip()
    last_media = context.user_data.get("last_media")

    immediate_answer = format_context_answer(user_text, last_media)
    await msg.reply_text(immediate_answer)

    query = user_text
    if last_media and last_media.get("ocr_text") and len(user_text.split()) <= 3:
        query = f"{user_text} {last_media['ocr_text']}"

    articles = await asyncio.to_thread(crawl_news, query, 5)
    await msg.reply_text(format_news_results(user_text, articles))


def build_application(settings=None) -> Application:
    """Membangun instance python-telegram-bot Application beserta handler-nya."""
    cfg = settings or load_settings()
    if not cfg.bot_token or cfg.bot_token == "isi_token_dari_botfather":
        raise RuntimeError(
            "BOT_TOKEN belum dikonfigurasi. Salin .env.example menjadi .env lalu isi token dari @BotFather."
        )

    app = Application.builder().token(cfg.bot_token).build()
    app.bot_data["settings"] = cfg
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("help", help_command))
    app.add_handler(CommandHandler("tentang", about_command))
    app.add_handler(
        MessageHandler(
            filters.PHOTO | filters.Document.IMAGE,
            check_media,
        )
    )
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_text))
    return app


def main() -> None:
    settings = load_settings()
    app = build_application(settings)
    logger.info("TabayyunBot siap menerima gambar di Telegram (polling)...")
    app.run_polling()


if __name__ == "__main__":
    main()
