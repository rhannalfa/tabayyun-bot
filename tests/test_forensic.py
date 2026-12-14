import hashlib
from pathlib import Path
from PIL import Image

from forensic import (
    analyze_poster_signals,
    clean_ocr_lines,
    detect_hoax_cues,
    detect_media_kind,
    fact_links,
    identify_image_context,
    metadata,
    sha256,
)


def _create_sample_image(path: Path) -> None:
    img = Image.new("RGB", (64, 48), color=(15, 110, 80))
    exif = img.getexif()
    exif[305] = "TabayyunTestEditor"
    img.save(path, format="JPEG", exif=exif)


def test_detect_media_kind():
    assert detect_media_kind("foto.jpg") == "image"
    assert detect_media_kind("berkas.bin", mime_type="image/png") == "image"
    assert detect_media_kind("suara.ogg") is None
    assert detect_media_kind("dokumen.pdf", mime_type="application/pdf") is None


def test_sha256_and_image_metadata(tmp_path):
    img_path = tmp_path / "uji.jpg"
    _create_sample_image(img_path)

    expected_hash = hashlib.sha256(img_path.read_bytes()).hexdigest()
    assert sha256(img_path) == expected_hash

    meta = metadata(img_path, "image")
    assert "64x48" in meta
    assert "TabayyunTestEditor" in meta


def test_fact_links():
    empty = fact_links(None)
    assert "crawling" in empty.lower()

    links = fact_links("Rekaman tokoh A berpidato soal bantuan")
    assert "https://www.google.com/search?q=" in links


def test_identify_image_context_uses_caption_and_ocr(monkeypatch, tmp_path):
    img_path = tmp_path / "ss.jpg"
    _create_sample_image(img_path)

    monkeypatch.setattr("forensic.extract_image_text", lambda _p: "Headline Berita Penting")
    ctx = identify_image_context(img_path, caption="Apakah ini benar?")
    assert "Apakah ini benar?" in ctx.summary
    assert "Headline Berita Penting" in ctx.summary
    assert ctx.search_query == "Apakah ini benar?"

    ctx_no_caption = identify_image_context(img_path, caption=None)
    assert ctx_no_caption.search_query == "Headline Berita Penting"


def test_clean_ocr_lines_strips_social_noise_and_splits_glued_words():
    raw_lines = [
        "18:20",
        "CeritaAnda",
        "cartenszz_21 hei_pulll llsei.rvnp",
        "info_cileunyi",
        "Jalan depan Istana Jatinangor ditutupsementara,pengecoran berlangsungbeberapahari",
        "46 Disukaiolehauliyarahma19danlainnya",
    ]
    cleaned = clean_ocr_lines(raw_lines)
    assert "cartenszz_21" not in cleaned
    assert "CeritaAnda" not in cleaned
    assert "Disukaioleh" not in cleaned
    assert "Istana Jatinangor" in cleaned
    assert "ditutup sementara" in cleaned
    assert "cileunyi" in cleaned.lower()


def test_detect_hoax_cues_and_poster_ocr():
    cleaned = clean_ocr_lines([
        ("Ustadz", 0.99),
        ("AdiHidayat", 0.99),
        ("BERBAGAIHADIAH", 0.99),
        ("SERATUS JUTA", 0.95),
    ])
    assert "Adi Hidayat" in cleaned
    assert "SERATUS JUTA" in cleaned

    warning = detect_hoax_cues(cleaned)
    assert "Pencatutan Tokoh" in warning


def test_analyze_poster_signals_classifies_dakwah_and_scam_posters():
    p_type_scam, checklist_scam = analyze_poster_signals(
        "Ustadz Adi Hidayat BERBAGAI HADIAH SERATUS JUTA",
        has_camera_exif=False,
        likely_screenshot=True,
        software="tidak ada",
        hoax_warning="Peringatan Pola Pencatutan Tokoh",
    )
    assert p_type_scam == "Poster Pencatutan / Giveaway"
    assert "klarifikasi [HOAKS]" in checklist_scam

    p_type_dakwah, checklist_dakwah = analyze_poster_signals(
        "Kajian Rutin Masjid Al-Ikhlas Infaq Donasi BSI 123456",
        has_camera_exif=False,
        likely_screenshot=True,
        software="Canva",
        hoax_warning="",
    )
    assert p_type_dakwah == "Poster Dakwah / Kajian / Donasi"
    assert "rekening/QRIS" in checklist_dakwah

    p_type_photo, checklist_photo = analyze_poster_signals(
        "",
        has_camera_exif=True,
        likely_screenshot=False,
        software="tidak ada",
        hoax_warning="",
    )
    assert p_type_photo == "Foto Kamera / Gambar Umum"
    assert checklist_photo == ""
