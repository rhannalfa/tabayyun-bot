"""Antarmuka web FastAPI untuk TabayyunBot (TabayyunWeb)."""

import asyncio
from dataclasses import asdict
import logging
import os
from pathlib import Path
import tempfile
from typing import Any

from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
import uvicorn

from config import load_settings
from detector import analyze
from forensic import (
    detect_media_kind,
    identify_image_context,
    metadata,
    sha256,
)
from news_crawler import build_search_query, crawl_news
from report import (
    SCREENSHOT_AI_NOTE,
    TABAYYUN_NOTICE,
    format_context_answer,
    summarize_top_indication,
)

BASE_DIR = Path(__file__).resolve().parent
STATIC_DIR = BASE_DIR / "static"

logger = logging.getLogger("tabayyun-web")

app = FastAPI(
    title="TabayyunBot Web",
    description=(
        "Pemeriksaan awal indikasi manipulasi gambar & suara (AI, OCR, EXIF, SHA-256) "
        "dan crawling berita otomatis berbasis prinsip Tabayyun."
    ),
    version="1.0.0",
)

if STATIC_DIR.is_dir():
    app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")


class CrawlRequest(BaseModel):
    query: str = Field(..., min_length=1, max_length=500)
    ocr_text: str = Field(default="", max_length=500)
    last_media: dict[str, Any] | None = None


def _analyze_file_sync(
    path: Path,
    kind: str,
    caption: str,
    image_model: str,
    audio_model: str,
    filename: str,
) -> dict[str, Any]:
    results = analyze(path, kind, image_model=image_model, audio_model=audio_model)
    meta_info = metadata(path, kind)
    digest = sha256(path)

    if kind == "image":
        ctx = identify_image_context(path, caption)
        context_summary = ctx.summary
        search_query = ctx.search_query
        ocr_text = ctx.ocr_text
        is_screenshot = ctx.is_likely_screenshot
        hoax_cues_warning = ctx.hoax_cues_warning
    else:
        cleaned = caption.strip()
        context_summary = (
            f'Konteks pengguna: "{cleaned}"'
            if cleaned
            else "Belum ada caption konteks untuk rekaman suara ini."
        )
        search_query = cleaned
        ocr_text = ""
        is_screenshot = False
        hoax_cues_warning = ""

    return {
        "kind": kind,
        "filename": filename,
        "scores": results,
        "top_indication": summarize_top_indication(results),
        "is_likely_screenshot": is_screenshot,
        "screenshot_note": SCREENSHOT_AI_NOTE if is_screenshot else "",
        "hoax_cues_warning": hoax_cues_warning,
        "context_summary": context_summary,
        "ocr_text": ocr_text,
        "search_query": search_query,
        "metadata": meta_info,
        "sha256": digest,
        "notice": TABAYYUN_NOTICE,
    }


@app.get("/", include_in_schema=False)
async def serve_index() -> FileResponse:
    index_path = STATIC_DIR / "index.html"
    if not index_path.is_file():
        raise HTTPException(status_code=404, detail="Halaman utama tidak ditemukan.")
    return FileResponse(index_path)


@app.get("/api/health")
async def health() -> dict[str, str]:
    return {"status": "ok", "service": "tabayyun-web"}


@app.post("/api/analyze")
async def analyze_media(
    file: UploadFile = File(...),
    caption: str = Form(default=""),
) -> dict[str, Any]:
    settings = load_settings()
    filename = Path(file.filename or "media").name
    kind = detect_media_kind(filename, file.content_type)
    if kind not in ("image", "audio"):
        raise HTTPException(
            status_code=400,
            detail="Format file tidak didukung. Unggah gambar (JPG/PNG/WEBP) atau audio (WAV/MP3/OGG).",
        )

    ext = Path(filename).suffix or (".jpg" if kind == "image" else ".wav")

    with tempfile.TemporaryDirectory(prefix="tabayyun_web_") as folder:
        target_path = Path(folder) / f"upload{ext}"
        total_bytes = 0

        try:
            with open(target_path, "wb") as out_file:
                while True:
                    chunk = await file.read(1024 * 256)
                    if not chunk:
                        break
                    total_bytes += len(chunk)
                    if total_bytes > settings.max_file_bytes:
                        max_mb = settings.max_file_bytes // (1024 * 1024)
                        raise HTTPException(
                            status_code=413,
                            detail=f"Ukuran file melebihi batas maksimal {max_mb} MB.",
                        )
                    out_file.write(chunk)

            if total_bytes == 0:
                raise HTTPException(status_code=400, detail="File yang diunggah kosong.")

            payload = await asyncio.to_thread(
                _analyze_file_sync,
                target_path,
                kind,
                caption,
                settings.image_model,
                settings.audio_model,
                filename,
            )
            return payload
        except HTTPException:
            raise
        except Exception as exc:
            logger.exception("Gagal menganalisis file web kind=%s", kind)
            raise HTTPException(
                status_code=422,
                detail="File tidak dapat diproses. Pastikan format media valid dan tidak rusak.",
            ) from exc


@app.post("/api/crawl")
async def crawl_context_news(req: CrawlRequest) -> dict[str, Any]:
    user_text = req.query.strip()
    if not user_text:
        raise HTTPException(status_code=400, detail="Pertanyaan atau konteks tidak boleh kosong.")

    answer = format_context_answer(user_text, req.last_media)

    crawl_query = user_text
    if req.ocr_text.strip() and len(user_text.split()) <= 3:
        crawl_query = f"{user_text} {req.ocr_text.strip()}"

    articles = await asyncio.to_thread(crawl_news, crawl_query, 5)
    search_terms = build_search_query(crawl_query) or user_text

    return {
        "answer": answer,
        "search_terms": search_terms,
        "articles": [asdict(art) for art in articles],
    }


def main() -> None:
    port = int(os.environ.get("PORT", "8000"))
    uvicorn.run("web_app:app", host="0.0.0.0", port=port, reload=False)


if __name__ == "__main__":
    main()
