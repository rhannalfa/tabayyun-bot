"""Utilitas forensik media: hash SHA-256, ekstraksi metadata, OCR konteks gambar, dan deteksi pola pencatutan."""

from dataclasses import dataclass
from functools import lru_cache
import hashlib
from pathlib import Path
import re
from urllib.parse import quote_plus
from PIL import Image, UnidentifiedImageError

IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp", ".bmp", ".tiff", ".gif"}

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
    "berbagai",
    "berbagi",
    "hadiah",
    "total",
    "seratus",
    "juta",
    "miliar",
    "rezeki",
    "untuk",
    "semua",
    "masyarakat",
    "indonesia",
    "hidayat",
    "somad",
    "ustadz",
    "ustaz",
)

PRIZE_SCAM_KEYWORDS = (
    "hadiah",
    "seratus juta",
    "100 juta",
    "juta",
    "miliar",
    "giveaway",
    "undian",
    "berbagi rezeki",
    "bagi-bagi",
    "bantuan dana",
    "transfer",
    "klaim hadiah",
    "pemenang",
)

FIGURE_KEYWORDS = (
    "ustadz",
    "ustaz",
    "ustade",
    "ulama",
    "habib",
    "kyai",
    "kiai",
    "syekh",
    "adi hidayat",
    "abdul somad",
    "buya yahya",
    "presiden",
    "menteri",
    "gubernur",
)

DAKWAH_POSTER_KEYWORDS = (
    "kajian",
    "tabligh",
    "tablig",
    "ceramah",
    "masjid",
    "mushola",
    "musala",
    "majelis",
    "pesantren",
    "infaq",
    "infak",
    "sedekah",
    "zakat",
    "wakaf",
    "donasi",
    "ramadan",
    "ramadhan",
    "muharram",
    "maulid",
    "mui",
    "kemenag",
    "baznas",
    "muhammadiyah",
    "nahdlatul",
)

PAYMENT_CONTACT_KEYWORDS = (
    "rekening",
    "transfer",
    "bsi",
    "bri",
    "bca",
    "mandiri",
    "bni",
    "qris",
    "dana",
    "ovo",
    "gopay",
    "wa.me",
    "bit.ly",
    "s.id",
    "daftar",
    "hubungi",
)

EDITOR_SOFTWARE_KEYWORDS = (
    "canva",
    "photoshop",
    "corel",
    "illustrator",
    "figma",
    "picsart",
    "pixellab",
    "gimp",
    "snapseed",
    "capcut",
)


@dataclass(frozen=True)
class MediaContext:
    summary: str
    ocr_text: str
    search_query: str
    has_camera_exif: bool
    is_likely_screenshot: bool
    poster_type: str = "Foto Umum"
    poster_checklist: str = ""
    hoax_cues_warning: str = ""


def detect_media_kind(path: str | Path, mime_type: str | None = None) -> str | None:
    """Memeriksa apakah berkas adalah gambar ('image') dari MIME type atau ekstensi."""
    if mime_type and mime_type.lower().startswith("image/"):
        return "image"

    ext = Path(path).suffix.lower()
    if ext in IMAGE_EXTENSIONS:
        return "image"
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
    """Memecah kata majemuk/CamelCase yang menempel akibat spasi hilang di OCR."""
    # Pecah CamelCase (mis. AdiHidayat -> Adi Hidayat, untukSemua -> untuk Semua)
    camel = re.sub(r"([a-z])([A-Z])", r"\1 \2", token)
    if " " in camel:
        out: list[str] = []
        for part in camel.split():
            out.extend(_split_glued_words(part))
        return out

    lower = token.lower()
    if len(lower) < 9 or "_" in lower or "." in lower:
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


def clean_ocr_lines(
    raw_lines: list[str] | list[tuple[str, float]],
    max_chars: int = 320,
) -> str:
    """Membersihkan noise UI media sosial, timestamp, handle akun, dan kata menempel."""
    cleaned_segments: list[str] = []
    seen_segments: set[str] = set()
    extra_hints: list[str] = []

    for item in raw_lines:
        if isinstance(item, tuple):
            line, conf = str(item[0]).strip(), float(item[1])
        else:
            line, conf = str(item).strip(), 0.90

        if not line:
            continue
        low = line.lower()

        if any(noise in low for noise in UI_NOISE_PATTERNS):
            continue
        if re.fullmatch(r"[\d:./\-\s]+", line) and not re.fullmatch(r"\d{2,4}", line):
            continue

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
            if ("_" in w or "." in w) and not w_low.startswith("info"):
                continue
            if w_low.startswith("info") and ("_" in w_low or len(w_low) > 6):
                continue
            if re.fullmatch(r"\d+/\d+", w):
                continue
            if len(w) <= 2 and w_low not in ("di", "ke", "rt", "rw"):
                continue
            # Perbaiki typo OCR umum pada gelar dakwah (Ustade -> Ustadz)
            if w_low == "ustade":
                w = "Ustadz"

            kept_words.extend(_split_glued_words(w))

        if not kept_words:
            continue

        # Baris 1-2 kata hanya disimpan bila OCR sangat yakin (>= 0.88) dan katanya jelas
        if len(kept_words) < 3:
            is_clear_short = conf >= 0.88 and all(
                len(tok) >= 3 or tok.isdigit() for tok in kept_words
            )
            if not is_clear_short:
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


def extract_image_text(path: str | Path, max_chars: int = 320) -> str:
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

        candidate_lines: list[tuple[str, float]] = []
        for item in result:
            if len(item) < 3:
                continue
            box, text, conf = item[0], str(item[1]).strip(), float(item[2])
            if not text or conf < 0.60:
                continue
            if text.isupper() and conf < 0.80:
                continue
            try:
                y_top = min(pt[1] for pt in box)
                if img_height >= 800 and y_top < img_height * 0.12 and len(text.split()) <= 4:
                    continue
            except Exception:
                pass
            candidate_lines.append((text, conf))

        return clean_ocr_lines(candidate_lines, max_chars=max_chars)
    except Exception:
        return ""


def detect_hoax_cues(text: str) -> str:
    """Mendeteksi pola umum poster penipuan/pencatutan tokoh (hadiah uang/dana besar)."""
    low = (text or "").lower()
    if not low:
        return ""

    has_prize = any(kw in low for kw in PRIZE_SCAM_KEYWORDS)
    has_figure = any(kw in low for kw in FIGURE_KEYWORDS)

    if has_prize and has_figure:
        return (
            "Peringatan Pola Pencatutan Tokoh: Teks memuat klaim hadiah/dana besar yang "
            "disandingkan dengan nama tokoh dakwah/publik. Foto asli yang ditempel ke poster "
            "promosi tetap terbaca 'Real' oleh model deteksi wajah/piksel, sehingga wajib cek "
            "berita klarifikasi di bawah."
        )
    if has_prize:
        return (
            "Peringatan Pola Giveaway/Hadiah: Gambar memuat penawaran hadiah uang bernilai besar. "
            "Model AI hanya memeriksa keaslian piksel foto, bukan kebenaran promo — pastikan "
            "verifikasi ke sumber resmi."
        )
    return ""


def _inspect_image_exif(path: str | Path) -> tuple[str, bool, bool, str]:
    try:
        with Image.open(path) as img:
            exif = img.getexif()
            info = (
                f"Format: {img.format or 'tidak diketahui'}, "
                f"Resolusi: {img.width}x{img.height}, Mode: {img.mode}"
            )
            software = str(exif.get(305, "tidak ada"))
            taken = exif.get(306, "tidak ada")
            camera_make = str(exif.get(271, "")).strip()
            camera_model = str(exif.get(272, "")).strip()
            device = f"{camera_make} {camera_model}".strip()
            has_camera = bool(device or taken != "tidak ada")
            tall_mobile_ratio = (img.height / max(img.width, 1)) >= 1.6
            likely_ss = (not has_camera) and (
                tall_mobile_ratio or "screenshot" in software.lower()
            )
            text = (
                f"{info}\n"
                f"Perangkat kamera: {device or 'tidak ada (kemungkinan screenshot/poster/unduhan web)'}\n"
                f"Software editor: {software}\n"
                f"Waktu EXIF: {taken}"
            )
            return text, has_camera, likely_ss, software
    except UnidentifiedImageError:
        return "Format gambar tidak dikenali", False, False, ""


def analyze_poster_signals(
    combined_text: str,
    *,
    has_camera_exif: bool,
    likely_screenshot: bool,
    software: str,
    hoax_warning: str,
) -> tuple[str, str]:
    """Mengklasifikasikan jenis poster/gambar dan menyusun checklist verifikasi poster."""
    low = (combined_text or "").lower()
    sw_low = (software or "").lower()
    is_editor = any(ed in sw_low for ed in EDITOR_SOFTWARE_KEYWORDS)
    is_poster_like = (not has_camera_exif) and (len(low) >= 15 or is_editor or likely_screenshot)

    has_dakwah = any(kw in low for kw in DAKWAH_POSTER_KEYWORDS) or any(
        kw in low for kw in FIGURE_KEYWORDS
    )
    has_payment_or_link = any(kw in low for kw in PAYMENT_CONTACT_KEYWORDS) or bool(
        re.search(r"(?:\+62|08)\d{6,}", low)
    )

    if hoax_warning:
        poster_type = "Poster Pencatutan / Giveaway"
        checklist = (
            "Checklist Verifikasi Poster:\n"
            "- Jangan klik tautan atau transfer biaya admin sebelum konfirmasi.\n"
            "- Cek akun resmi tokoh/lembaga terkait serta berita klarifikasi [HOAKS]."
        )
        return poster_type, checklist

    if has_dakwah and is_poster_like:
        poster_type = "Poster Dakwah / Kajian / Donasi"
        extra = (
            "Periksa nomor rekening/QRIS/tautan pendaftaran langsung ke situs atau pengurus masjid resmi."
            if has_payment_or_link
            else "Pastikan jadwal, lokasi, dan nama pemateri sesuai pengumuman kanal resmi penyelenggara."
        )
        checklist = (
            "Checklist Verifikasi Poster:\n"
            f"- {extra}\n"
            "- Poster desain grafis tidak selalu terdeteksi 'Fake' oleh AI karena foto tokoh sering ditempel dari foto asli."
        )
        return poster_type, checklist

    if is_poster_like:
        poster_type = "Poster / Screenshot Informasi"
        checklist = (
            "Checklist Verifikasi Poster/Screenshot:\n"
            "- Teks pada poster dapat diedit ulang tanpa mengubah piksel foto utama.\n"
            "- Bandingkan klaim poster dengan liputan berita tepercaya di bawah."
        )
        return poster_type, checklist

    return "Foto Kamera / Gambar Umum", ""


def identify_image_context(path: str | Path, caption: str | None = None) -> MediaContext:
    """Mengidentifikasi konteks gambar/poster dari caption, teks OCR, EXIF, dan pola hoaks."""
    _, has_camera_exif, likely_ss, software = _inspect_image_exif(path)
    ocr_text = extract_image_text(path)
    cleaned_caption = (caption or "").strip()

    is_screenshot = likely_ss or (not has_camera_exif and len(ocr_text) >= 20)
    combined_text = " ".join(part for part in (cleaned_caption, ocr_text) if part).strip()
    hoax_warning = detect_hoax_cues(combined_text)
    poster_type, poster_checklist = analyze_poster_signals(
        combined_text,
        has_camera_exif=has_camera_exif,
        likely_screenshot=is_screenshot,
        software=software,
        hoax_warning=hoax_warning,
    )

    parts = [f"Jenis gambar terdeteksi: {poster_type}"]
    if cleaned_caption:
        parts.append(f'Konteks Anda: "{cleaned_caption}"')
    if ocr_text:
        parts.append(f'Teks utama terbaca di gambar: "{ocr_text}"')
    if not cleaned_caption and not ocr_text:
        origin_hint = (
            "memiliki jejak EXIF kamera"
            if has_camera_exif
            else "tidak memiliki EXIF kamera (ciri umum screenshot, poster, atau gambar web)"
        )
        parts.append(
            f"Tidak ada caption maupun teks berita terbaca pada gambar; secara metadata gambar ini {origin_hint}."
        )

    search_query = cleaned_caption or ocr_text
    if hoax_warning and search_query and "hoaks" not in search_query.lower():
        search_query = f"{search_query} hoaks"

    return MediaContext(
        summary="\n".join(parts),
        ocr_text=ocr_text,
        search_query=search_query,
        has_camera_exif=has_camera_exif,
        is_likely_screenshot=is_screenshot,
        poster_type=poster_type,
        poster_checklist=poster_checklist,
        hoax_cues_warning=hoax_warning,
    )


def metadata(path: str | Path, kind: str = "image") -> str:
    """Mengekstrak metadata gambar (Pillow EXIF)."""
    if kind == "image":
        meta_text, _, _, _ = _inspect_image_exif(path)
        return meta_text

    return "jenis media tidak didukung"


def fact_links(query: str | None) -> str:
    """Menyusun tautan pencarian berita cadangan bila tidak dilakukan crawling."""
    cleaned = (query or "").strip()
    if not cleaned:
        return "Belum ada konteks/caption. Kirimkan pertanyaan atau konteks untuk crawling berita."
    q = quote_plus(cleaned[:150])
    return f"Penelusuran Berita: https://www.google.com/search?q={q}"
