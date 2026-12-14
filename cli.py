"""CLI lokal untuk menguji forensik, OCR konteks, crawling berita, & model AI gambar."""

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
        description="Periksa file gambar secara lokal dengan alur TabayyunBot."
    )
    parser.add_argument("file", type=Path, help="Path file gambar")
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
    if kind != "image":
        print(f"Format gambar tidak didukung: {args.file.suffix}", file=sys.stderr)
        raise SystemExit(1)

    settings = load_settings()
    if args.forensic_only:
        results = [{"label": "(Mode forensik saja — model dilewati)", "score": 0.0}]
    else:
        results = analyze(args.file, "image", image_model=settings.image_model)

    ctx = identify_image_context(args.file, args.caption)

    print(
        format_report(
            results=results,
            meta_info=metadata(args.file, "image"),
            digest=sha256(args.file),
            kind="image",
            context_summary=ctx.summary,
            is_likely_screenshot=ctx.is_likely_screenshot,
            hoax_cues_warning=ctx.hoax_cues_warning,
            poster_checklist=ctx.poster_checklist,
        )
    )

    if ctx.search_query and not args.no_crawl:
        print("\n" + "=" * 40 + "\n")
        articles = crawl_news(ctx.search_query, limit=5)
        print(format_news_results(ctx.search_query, articles))


if __name__ == "__main__":
    main()
