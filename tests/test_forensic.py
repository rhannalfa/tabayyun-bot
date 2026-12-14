import hashlib
from pathlib import Path
import wave
from PIL import Image

from forensic import (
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


def _create_sample_wav(path: Path) -> None:
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(16000)
        wf.writeframes(b"\x00\x00" * 1600)


def test_detect_media_kind():
    assert detect_media_kind("foto.jpg") == "image"
    assert detect_media_kind("suara.ogg") == "audio"
    assert detect_media_kind("berkas.bin", mime_type="image/png") == "image"
    assert detect_media_kind("berkas.bin", mime_type="audio/ogg") == "audio"
    assert detect_media_kind("dokumen.pdf", mime_type="application/pdf") is None


def test_sha256_and_image_metadata(tmp_path):
    img_path = tmp_path / "uji.jpg"
    _create_sample_image(img_path)

    expected_hash = hashlib.sha256(img_path.read_bytes()).hexdigest()
    assert sha256(img_path) == expected_hash

    meta = metadata(img_path, "image")
    assert "64x48" in meta
    assert "TabayyunTestEditor" in meta


def test_audio_metadata(tmp_path):
    wav_path = tmp_path / "uji.wav"
    _create_sample_wav(wav_path)

    meta = metadata(wav_path, "audio")
    assert "16000" in meta or "duration" in meta.lower()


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
