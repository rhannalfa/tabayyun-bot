"""CLI lokal untuk menguji forensik, OCR konteks, crawling berita, & model AI."""

import argparse
from pathlib import Path
import sys

from config import load_settings
from detector import analyze
from forensic import detect_media_kind, identify_image_context, metadata, sha256
from news_crawler import crawl_news, format_news_results
from report import format_report


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Periksa file gambar/audio secara lokal dengan alur TabayyunBot."
    )
    parser.add_argument("file", type=Path, help="Path file gambar atau audio")
    parser.add_argument(
        "--caption",
        default="",
        help="Caption/konteks opsional untuk crawling berita otomatis",
    )
    parser.add_argument(
        "--forensic-only",
        action="store_true",
        help="Lewati model AI; hanya jalankan konteks OCR, metadata, SHA-256, dan crawling berita",
    )
    parser.add_argument(
        "--no-crawl",
        action="store_true",
        help="Jangan melakukan request crawling berita ke internet",
    )
    args = parser.parse_args()

    if not args.file.is_file():
        print(f"File tidak ditemukan: {args.file}", file=sys.stderr)
        raise SystemExit(1)

    kind = detect_media_kind(args.file)
    if not kind:
        print(f"Format file tidak didukung: {args.file.suffix}", file=sys.stderr)
        raise SystemExit(1)

    settings = load_settings()
    if args.forensic_only:
        results = [{"label": "(Mode forensik saja — model dilewati)", "score": 0.0}]
    else:
        results = analyze(
            args.file,
            kind,
            image_model=settings.image_model,
            audio_model=settings.audio_model,
        )

    search_query = args.caption.strip()
    context_summary = None
    is_screenshot = False
    hoax_warning = ""
    if kind == "image":
        ctx = identify_image_context(args.file, args.caption)
        context_summary = ctx.summary
        search_query = ctx.search_query
        is_screenshot = ctx.is_likely_screenshot
        hoax_warning = ctx.hoax_cues_warning

    print(
        format_report(
            results=results,
            meta_info=metadata(args.file, kind),
            digest=sha256(args.file),
            kind=kind,
            context_summary=context_summary,
            is_likely_screenshot=is_screenshot,
            hoax_cues_warning=hoax_warning,
        )
    )

    if search_query and not args.no_crawl:
        print("\n" + "=" * 40 + "\n")
        articles = crawl_news(search_query, limit=5)
        print(format_news_results(search_query, articles))


if __name__ == "__main__":
    main()
