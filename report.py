"""Penyusun laporan hasil analisis dan jawaban kontekstual TabayyunBot."""

from typing import Any

TELEGRAM_MAX_LEN = 4096

TABAYYUN_NOTICE = (
    "Catatan Tabayyun (QS. Al-Hujurat: 6):\n"
    "Skor model AI adalah indikasi awal, BUKAN vonis mutlak. "
    "Periksa sumber resmi sebelum menyebarkan."
)

SCREENSHOT_AI_NOTE = (
    "Catatan visual: Gambar ini terdeteksi menyerupai screenshot/poster berteks (tanpa EXIF kamera). "
    "Model deepfake dilatih untuk foto wajah/kamera, sehingga screenshot UI media sosial "
    "sering memicu skor 'Fake' tinggi meskipun informasi aslinya benar."
)


def summarize_top_indication(results: list[dict[str, Any]]) -> str:
    """Membuat ringkasan satu kalimat dari skor tertinggi model."""
    if not results:
        return "Model tidak menghasilkan skor indikasi."
    top = results[0]
    return f"{top['label']} ({top['score']:.1%})"


def format_report(
    results: list[dict[str, Any]],
    meta_info: str,
    digest: str,
    links: str = "",
    kind: str = "image",
    context_summary: str | None = None,
    is_likely_screenshot: bool = False,
    hoax_cues_warning: str = "",
) -> str:
    """Merangkai laporan identifikasi media, konteks, metadata, dan SHA-256."""
    kind_label = "Gambar" if kind == "image" else "Suara/Audio"
    if results:
        scores = "\n".join(f"- {r['label']}: {r['score']:.1%}" for r in results)
    else:
        scores = "- Tidak ada skor dari model."

    sections = [
        f"Identifikasi Awal ({kind_label})",
        "-" * 32,
        f"Indikasi model AI:\n{scores}",
    ]

    if hoax_cues_warning:
        sections.append(hoax_cues_warning)

    if is_likely_screenshot and kind == "image":
        sections.append(SCREENSHOT_AI_NOTE)

    if context_summary:
        sections.append(f"Konteks Teridentifikasi:\n{context_summary}")

    sections.append(f"Metadata File:\n{meta_info}")
    sections.append(f"Sidik Jari File (SHA-256):\n{digest}")

    if links:
        sections.append(f"Tautan terkait:\n{links}")

    sections.append(TABAYYUN_NOTICE)
    report = "\n\n".join(sections)

    if len(report) <= TELEGRAM_MAX_LEN:
        return report

    overflow = len(report) - TELEGRAM_MAX_LEN + 30
    trimmed_meta = meta_info[: max(80, len(meta_info) - overflow)] + "\n...(dipotong)"
    sections[sections.index(f"Metadata File:\n{meta_info}")] = (
        f"Metadata File:\n{trimmed_meta}"
    )
    return "\n\n".join(sections)[:TELEGRAM_MAX_LEN]


def format_context_answer(user_text: str, last_media: dict[str, Any] | None = None) -> str:
    """Menyusun jawaban langsung atas pertanyaan/konteks user sebelum crawling berita."""
    cleaned = user_text.strip()
    lower = cleaned.lower()

    if any(
        phrase in lower
        for phrase in ("kamu siapa", "kamu itu apa", "siapa kamu", "apa itu tabayyun")
    ):
        return (
            "Saya TabayyunBot — asisten pemeriksa indikasi manipulasi gambar/suara "
            "dan penelusur berita otomatis.\n"
            "Saya akan langsung mencarikan berita terkait pertanyaan Anda sekarang..."
        )

    if last_media:
        kind_name = "gambar" if last_media.get("kind") == "image" else "audio"
        top_indication = last_media.get("top_indication", "-")
        return (
            f"Baik, pertanyaan/konteks Anda terkait {kind_name} terakhir "
            f"(indikasi AI: {top_indication}) sudah saya terima:\n"
            f"\"{cleaned}\"\n\n"
            "Sedang melakukan crawling berita untuk mencari web dan liputan yang sesuai..."
        )

    return (
        f"Pertanyaan/konteks diterima: \"{cleaned}\"\n"
        "Sedang melakukan crawling berita dari media tepercaya untuk Anda..."
    )
