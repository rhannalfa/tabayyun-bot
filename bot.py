"""Alur utama Telegram Bot TabayyunBot dengan identifikasi konteks & crawling berita otomatis."""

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
    """Mengambil objek media Telegram, jenisnya ('image'/'audio'), dan ekstensi."""
    if message.photo:
        return message.photo[-1], "image", ".jpg"

    if message.voice:
        return message.voice, "audio", ".ogg"

    if message.audio:
        ext = Path(message.audio.file_name or "").suffix or ".mp3"
        return message.audio, "audio", ext

    doc = message.document
    if doc:
        kind = detect_media_kind(doc.file_name or "file", doc.mime_type)
        ext = Path(doc.file_name or "").suffix or (
            ".jpg" if kind == "image" else ".bin"
        )
        return doc, kind, ext

    return None, None, ""


async def start(update: Update, _context: ContextTypes.DEFAULT_TYPE) -> None:
    await update.message.reply_text(
        "Assalamu'alaikum. Saya TabayyunBot.\n\n"
        "Cara pakai:\n"
        "1. Kirim gambar/screenshot atau suara (boleh dengan caption konteks), "
        "bot akan mengidentifikasi gambar beserta konteksnya lalu otomatis melakukan "
        "crawling berita terkait.\n"
        "2. Anda juga bisa langsung bertanya atau menuliskan konteks setelah mengirim "
        "gambar — bot akan langsung menjawab lalu mencarikan berita yang sesuai.\n\n"
        "Privasi: File media hanya diproses sementara dan langsung dihapus dari server.\n"
        "Perintah: /help | /tentang"
    )


async def help_command(update: Update, _context: ContextTypes.DEFAULT_TYPE) -> None:
    await update.message.reply_text(
        "Panduan TabayyunBot:\n"
        "- Kirim foto/dokumen gambar (JPG/PNG/WEBP) atau voice note/audio (maks. 20 MB).\n"
        "- Tambahkan caption klaim, atau tulis pertanyaan setelah gambar dikirim.\n"
        "- Jika gambar berupa screenshot berisi teks, bot otomatis membaca teksnya (OCR) "
        "untuk membantu crawling berita.\n"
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
    kind: str,
    caption: str | None,
    image_model: str,
    audio_model: str,
) -> MediaAnalysisResult:
    results = analyze(path, kind, image_model=image_model, audio_model=audio_model)
    meta_info = metadata(path, kind)
    digest = sha256(path)

    if kind == "image":
        ctx: MediaContext = identify_image_context(path, caption)
        context_summary = ctx.summary
        search_query = ctx.search_query
        ocr_text = ctx.ocr_text
    else:
        cleaned = (caption or "").strip()
        context_summary = (
            f"Konteks pengguna: \"{cleaned}\""
            if cleaned
            else "Belum ada caption konteks untuk rekaman suara ini."
        )
        search_query = cleaned
        ocr_text = ""

    report_text = format_report(
        results=results,
        meta_info=meta_info,
        digest=digest,
        kind=kind,
        context_summary=context_summary,
        is_likely_screenshot=ctx.is_likely_screenshot if kind == "image" else False,
        hoax_cues_warning=ctx.hoax_cues_warning if kind == "image" else "",
    )
    return MediaAnalysisResult(
        report_text=report_text,
        search_query=search_query,
        top_indication=summarize_top_indication(results),
        ocr_text=ocr_text,
    )


async def check_media(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    msg = update.message
    if not msg:
        return

    settings = context.bot_data.get("settings") or load_settings()
    media, kind, ext = extract_media_target(msg)

    if not media or kind not in ("image", "audio"):
        await msg.reply_text(
            "Format tidak didukung. Kirim gambar (foto/file) atau suara (voice note/audio)."
        )
        return

    if getattr(media, "file_size", None) and media.file_size > settings.max_file_bytes:
        max_mb = settings.max_file_bytes // (1024 * 1024)
        await msg.reply_text(f"Ukuran file melebihi batas maksimal {max_mb} MB.")
        return

    status_msg = await msg.reply_text("Sedang mengidentifikasi media dan konteksnya...")
    try:
        with tempfile.TemporaryDirectory(prefix="tabayyun_") as folder:
            target_path = os.path.join(folder, f"media{ext}")
            tg_file = await media.get_file()
            await tg_file.download_to_drive(target_path)

            analysis = await asyncio.to_thread(
                _process_media_sync,
                target_path,
                kind,
                msg.caption,
                settings.image_model,
                settings.audio_model,
            )
        # TemporaryDirectory otomatis menghapus file segera setelah keluar blok with

        context.user_data["last_media"] = {
            "kind": kind,
            "top_indication": analysis.top_indication,
            "ocr_text": analysis.ocr_text,
        }

        # 1. Jawab dulu hasil identifikasi media + konteksnya
        await status_msg.edit_text(analysis.report_text)

        # 2. Jika ada konteks (caption atau teks OCR), langsung crawling berita otomatis
        if analysis.search_query:
            articles = await asyncio.to_thread(crawl_news, analysis.search_query, 5)
            await msg.reply_text(format_news_results(analysis.search_query, articles))
        else:
            await msg.reply_text(
                "Gambar ini belum punya teks/caption konteks. "
                "Ketik pertanyaan atau konteks gambar ini (misal: \"foto banjir di daerah X\") "
                "agar saya langsung menjawab dan melakukan crawling berita yang sesuai."
            )
    except Exception:
        logger.exception("Gagal menganalisis media jenis=%s", kind)
        await status_msg.edit_text(
            "Maaf, file tidak dapat dianalisis. Coba kirim ulang dengan format standar (JPG/PNG/WAV/MP3/OGG)."
        )


async def handle_text(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Menjawab pertanyaan/konteks user terlebih dahulu, lalu melakukan crawling berita otomatis."""
    msg = update.message
    if not msg or not msg.text:
        return

    user_text = msg.text.strip()
    last_media = context.user_data.get("last_media")

    # 1. Bot langsung menjawab dulu
    immediate_answer = format_context_answer(user_text, last_media)
    await msg.reply_text(immediate_answer)

    # 2. Bot langsung melakukan crawling berita yang sesuai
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
            filters.PHOTO
            | filters.VOICE
            | filters.AUDIO
            | filters.Document.IMAGE
            | filters.Document.AUDIO,
            check_media,
        )
    )
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_text))
    return app


def main() -> None:
    settings = load_settings()
    app = build_application(settings)
    logger.info("TabayyunBot siap menerima pesan di Telegram (polling)...")
    app.run_polling()


if __name__ == "__main__":
    main()
