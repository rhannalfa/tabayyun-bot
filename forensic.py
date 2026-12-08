"""Utilitas forensik media: hash SHA-256, ekstraksi metadata, OCR konteks gambar, dan cek fakta."""

from dataclasses import dataclass
from functools import lru_cache
import hashlib
from pathlib import Path
import re
import shutil
import subprocess
from urllib.parse import quote_plus
from PIL import Image, UnidentifiedImageError

IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp", ".bmp", ".tiff", ".gif"}
AUDIO_EXTENSIONS = {".wav", ".mp3", ".ogg", ".oga", ".opus", ".flac", ".m4a", ".aac"}

UI_NOISE_PATTERNS = (
    "ceritaanda",
    "cerita anda",
    "your story",
    "disukaioleh",
    "disukai oleh",
    "danlainnya",
    "dan lainnya",
    "instogiom",
    "instagram",
    "kirim pesan",
    "lihat terjemahan",
    "balas",
    "komentar",
    "bagikan",
    "ikuti",
    "following",
    "followers",
)

COMPOUND_SPLITS = (
    "ditutup",
    "dibuka",
    "sementara",
    "berlangsung",
    "beberapa",
    "hari",
    "minggu",
    "bulan",
    "pengecoran",
    "perbaikan",
    "peristiwa",
    "kejadian",
    "sedang",
    "dilakukan",
    "akibat",
    "karena",
    "jalan",
    "warga",
    "banjir",
    "macet",
    "kebakaran",
    "kecelakaan",
    "resmi",
    "diduga",
)


@dataclass(frozen=True)
class MediaContext:
    summary: str
    ocr_text: str
    search_query: str
    has_camera_exif: bool
    is_likely_screenshot: bool


def detect_media_kind(path: str | Path, mime_type: str | None = None) -> str | None:
    """Menentukan jenis media ('image' atau 'audio') dari MIME type atau ekstensi."""
    if mime_type:
        lower_mime = mime_type.lower()
        if lower_mime.startswith("image/"):
            return "image"
        if lower_mime.startswith("audio/") or lower_mime == "application/ogg":
            return "audio"

    ext = Path(path).suffix.lower()
    if ext in IMAGE_EXTENSIONS:
        return "image"
    if ext in AUDIO_EXTENSIONS:
        return "audio"
    return None


def sha256(path: str | Path) -> str:
    """Menghitung digest SHA-256 secara streaming agar hemat memori."""
    with open(path, "rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


@lru_cache(maxsize=1)
def _get_ocr_engine():
    from rapidocr_onnxruntime import RapidOCR

    return RapidOCR()


def _split_glued_words(token: str) -> list[str]:
    """Memecah kata majemuk yang menempel akibat spasi hilang di OCR (mis. ditutupsementara)."""
    lower = token.lower()
    if len(lower) < 11 or "_" in lower or "." in lower:
        return [token]

    for part in COMPOUND_SPLITS:
        idx = lower.find(part)
        if idx == -1:
            continue
        before = token[:idx]
        matched = token[idx : idx + len(part)]
        after = token[idx + len(part) :]
        pieces: list[str] = []
        if len(before) >= 3:
            pieces.extend(_split_glued_words(before))
        pieces.append(matched)
        if len(after) >= 3:
            pieces.extend(_split_glued_words(after))
        if len(pieces) > 1:
            return pieces
    return [token]


def clean_ocr_lines(raw_lines: list[str], max_chars: int = 280) -> str:
    """Membersihkan noise UI media sosial, timestamp, handle akun, dan kata menempel."""
    cleaned_segments: list[str] = []
    seen_segments: set[str] = set()
    extra_hints: list[str] = []

    for raw in raw_lines:
        line = (raw or "").strip()
        if not line:
            continue
        low = line.lower()

        if any(noise in low for noise in UI_NOISE_PATTERNS):
            continue
        if re.fullmatch(r"[\d:./\-\s]+", line):
            continue

        # Ekstrak petunjuk daerah dari akun info publik (mis. info_cileunyi -> cileunyi)
        for m in re.finditer(r"\binfo[_.\s-]?([a-zA-Z]{4,})\b", low):
            place = m.group(1)
            if place not in extra_hints:
                extra_hints.append(place)

        words = re.findall(r"[0-9A-Za-zÀ-ÿ_.-]+", line)
        kept_words: list[str] = []
        for w in words:
            w_low = w.lower()
            if any(noise in w_low for noise in UI_NOISE_PATTERNS):
                continue
            # Buang username/handle seperti cartenszz_21, llsei.rvnp, hei_pulll
            if ("_" in w or "." in w) and not w_low.startswith("info"):
                continue
            if w_low.startswith("info") and ("_" in w_low or len(w_low) > 6):
                continue
            if re.fullmatch(r"\d+(?:/\d+)?", w):
                continue
            if len(w) <= 2 and w_low not in ("di", "ke", "rt", "rw"):
                continue
            # Abaikan potongan OCR pendek berhuruf kapital semua yang terpotong (mis. TNFO, CILCNYI)
            if w.isupper() and len(w) <= 6 and w_low not in ("jalan", "maaf", "info"):
                continue

            kept_words.extend(_split_glued_words(w))

        if len(kept_words) < 3:
            continue

        # Abaikan baris yang mayoritas berupa kapital acak/stiker rusak
        alpha_words = [w for w in kept_words if w.isalpha()]
        if alpha_words and sum(1 for w in alpha_words if w.isupper()) / len(alpha_words) > 0.7:
            continue

        segment = " ".join(kept_words)
        seg_key = segment.lower()
        if seg_key not in seen_segments:
            seen_segments.add(seg_key)
            cleaned_segments.append(segment)

    result = ". ".join(cleaned_segments).strip()
    if extra_hints:
        missing = [h for h in extra_hints if h not in result.lower()]
        if missing:
            result = f"{result} ({', '.join(missing)})".strip()
    return result[:max_chars]


def extract_image_text(path: str | Path, max_chars: int = 280) -> str:
    """Mengekstrak dan membersihkan teks pada gambar/screenshot menggunakan RapidOCR."""
    try:
        with Image.open(path) as img:
            img_height = img.height or 1
    except Exception:
        img_height = 1000

    try:
        ocr = _get_ocr_engine()
        result, _ = ocr(str(path))
        if not result:
            return ""

        candidate_lines: list[str] = []
        for item in result:
            if len(item) < 3:
                continue
            box, text, conf = item[0], str(item[1]).strip(), float(item[2])
            if not text or conf < 0.60:
                continue
            # Abaikan status bar paling atas (<12% tinggi gambar) pada screenshot panjang
            try:
                y_top = min(pt[1] for pt in box)
                if img_height >= 800 and y_top < img_height * 0.12 and len(text.split()) <= 4:
                    continue
            except Exception:
                pass
            candidate_lines.append(text)

        return clean_ocr_lines(candidate_lines, max_chars=max_chars)
    except Exception:
        return ""


def _inspect_image_exif(path: str | Path) -> tuple[str, bool, bool]:
    try:
        with Image.open(path) as img:
            exif = img.getexif()
            info = (
                f"Format: {img.format or 'tidak diketahui'}, "
                f"Resolusi: {img.width}x{img.height}, Mode: {img.mode}"
            )
            software = exif.get(305, "tidak ada")
            taken = exif.get(306, "tidak ada")
            camera_make = str(exif.get(271, "")).strip()
            camera_model = str(exif.get(272, "")).strip()
            device = f"{camera_make} {camera_model}".strip()
            has_camera = bool(device or taken != "tidak ada")
            tall_mobile_ratio = (img.height / max(img.width, 1)) >= 1.6
            likely_ss = (not has_camera) and (
                tall_mobile_ratio or "screenshot" in str(software).lower()
            )
            text = (
                f"{info}\n"
                f"Perangkat kamera: {device or 'tidak ada (kemungkinan screenshot/unduhan web)'}\n"
                f"Software editor: {software}\n"
                f"Waktu EXIF: {taken}"
            )
            return text, has_camera, likely_ss
    except UnidentifiedImageError:
        return "Format gambar tidak dikenali", False, False


def identify_image_context(path: str | Path, caption: str | None = None) -> MediaContext:
    """Mengidentifikasi konteks gambar dari caption pengguna, teks OCR bersih, dan EXIF."""
    _, has_camera_exif, likely_ss = _inspect_image_exif(path)
    ocr_text = extract_image_text(path)
    cleaned_caption = (caption or "").strip()

    is_screenshot = likely_ss or (not has_camera_exif and len(ocr_text) >= 20)
    parts = []
    if cleaned_caption:
        parts.append(f"Konteks Anda: \"{cleaned_caption}\"")
    if ocr_text:
        parts.append(f"Teks utama terbaca di gambar: \"{ocr_text}\"")
    if not parts:
        origin_hint = (
            "memiliki jejak EXIF kamera"
            if has_camera_exif
            else "tidak memiliki EXIF kamera (ciri umum screenshot, gambar web, atau kiriman terkompresi)"
        )
        parts.append(
            f"Tidak ada caption maupun teks berita terbaca pada gambar; secara metadata gambar ini {origin_hint}."
        )

    search_query = cleaned_caption or ocr_text
    return MediaContext(
        summary="\n".join(parts),
        ocr_text=ocr_text,
        search_query=search_query,
        has_camera_exif=has_camera_exif,
        is_likely_screenshot=is_screenshot,
    )


def _audio_metadata_ffprobe(path: str | Path) -> str | None:
    ffprobe_bin = shutil.which("ffprobe")
    if not ffprobe_bin:
        return None

    try:
        out = subprocess.run(
            [
                ffprobe_bin,
                "-v",
                "error",
                "-show_entries",
                "format=format_name,duration,bit_rate:format_tags",
                "-of",
                "default=nw=1",
                str(path),
            ],
            capture_output=True,
            text=True,
            timeout=30,
        )
        text = out.stdout.strip()
        return text[:800] if text else None
    except (OSError, subprocess.TimeoutExpired):
        return None


def _audio_metadata_soundfile(path: str | Path) -> str | None:
    try:
        import soundfile as sf

        info = sf.info(str(path))
        return (
            f"Format: {info.format} ({info.subtype})\n"
            f"Durasi: {info.duration:.2f} detik\n"
            f"Sample rate: {info.samplerate} Hz, Channel: {info.channels}"
        )
    except Exception:
        return None


def metadata(path: str | Path, kind: str) -> str:
    """Mengekstrak metadata gambar (Pillow EXIF) atau audio (ffprobe / soundfile)."""
    if kind == "image":
        meta_text, _, _ = _inspect_image_exif(path)
        return meta_text

    if kind == "audio":
        probe = _audio_metadata_ffprobe(path)
        if probe:
            return probe
        sf_info = _audio_metadata_soundfile(path)
        if sf_info:
            return sf_info
        return "tidak terbaca (ffprobe tidak tersedia dan format audio tidak didukung soundfile)"

    return "jenis media tidak didukung"


def fact_links(query: str | None) -> str:
    """Menyusun tautan pencarian berita cadangan bila tidak dilakukan crawling."""
    cleaned = (query or "").strip()
    if not cleaned:
        return "Belum ada konteks/caption. Kirimkan pertanyaan atau konteks untuk crawling berita."
    q = quote_plus(cleaned[:150])
    return f"Penelusuran Berita: https://www.google.com/search?q={q}"
