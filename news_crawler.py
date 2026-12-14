"""Crawler berita otomatis untuk membantu tabayyun dengan sumber web/media terkait."""

from dataclasses import dataclass
import re
from urllib.parse import parse_qs, quote_plus, urlparse
import xml.etree.ElementTree as ET

import httpx

STOPWORDS_ID = {
    "apakah",
    "benarkah",
    "benar",
    "tolong",
    "cek",
    "periksa",
    "cari",
    "carikan",
    "berita",
    "tentang",
    "mengenai",
    "soal",
    "ini",
    "itu",
    "yang",
    "dan",
    "di",
    "ke",
    "dari",
    "pada",
    "untuk",
    "dengan",
    "apa",
    "siapa",
    "kapan",
    "dimana",
    "bagaimana",
    "kenapa",
    "mengapa",
    "fakta",
    "asli",
    "palsu",
    "foto",
    "gambar",
    "rekaman",
    "suara",
    "video",
    "depan",
    "belakang",
    "sementara",
    "berlangsung",
    "beberapa",
    "hari",
    "sedang",
    "mohon",
    "maaf",
    "info",
    "untuk",
    "semua",
    "masyarakat",
    "seluruh",
    "indonesia",
    "bersama",
    "menebar",
    "kebahagiaan",
    "kebahagaan",
    "berbagai",
    "berbagi",
    "rezeki",
    "total",
}

DEFAULT_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
    )
}


@dataclass(frozen=True)
class NewsArticle:
    title: str
    source: str
    url: str
    published: str = ""


def build_search_query(text: str, max_terms: int = 6) -> str:
    """Menyaring kata tanya dan noise agar query pencarian berita ringkas dan relevan."""
    cleaned = re.sub(r"https?://\S+", " ", text or "")
    tokens = re.findall(r"[0-9A-Za-zÀ-ÿ-]+", cleaned)

    seen: set[str] = set()
    keywords: list[str] = []
    for tok in tokens:
        low = tok.lower()
        if low in STOPWORDS_ID or len(low) <= 2:
            continue
        if low.isdigit() and low not in ("100", "200", "500"):
            continue
        if low not in seen:
            seen.add(low)
            keywords.append(tok)

    selected = keywords[:max_terms] if keywords else tokens[:max_terms]
    return " ".join(selected).strip()


def build_query_candidates(text: str) -> list[str]:
    """Menghasilkan beberapa variasi query dari spesifik ke lebih luas jika hasil awal kosong."""
    primary = build_search_query(text, max_terms=6)
    if not primary:
        return []

    tokens = primary.split()
    candidates = [primary]

    if len(tokens) >= 5:
        candidates.append(" ".join(tokens[:4]))
    if len(tokens) >= 4:
        # Kombinasikan kata kunci awal & kata kunci akhir (sering memuat nama daerah/lokasi)
        tail_combo = " ".join([tokens[0], *tokens[-2:]])
        if tail_combo not in candidates:
            candidates.append(tail_combo)
    if len(tokens) >= 3:
        broad = " ".join(tokens[-3:])
        if broad not in candidates:
            candidates.append(broad)

    return candidates


def _unwrap_bing_url(raw_url: str) -> str:
    parsed = urlparse(raw_url)
    if "bing.com" in parsed.netloc and parsed.path.startswith("/news/apiclick"):
        target = parse_qs(parsed.query).get("url")
        if target:
            return target[0]
    return raw_url


def parse_bing_rss(xml_text: str, limit: int = 5) -> list[NewsArticle]:
    """Mem-parsing RSS Bing News menjadi daftar artikel dengan URL penerbit langsung."""
    root = ET.fromstring(xml_text)
    articles: list[NewsArticle] = []
    for item in root.findall(".//item"):
        title = (item.findtext("title") or "").strip()
        raw_link = (item.findtext("link") or "").strip()
        if not title or not raw_link:
            continue
        source = (
            item.findtext("{http://www.bing.com/schemas/sitemap/news}Source")
            or item.findtext("source")
            or "Media Berita"
        ).strip()
        pub_date = (item.findtext("pubDate") or "").strip()
        url = _unwrap_bing_url(raw_link)
        articles.append(
            NewsArticle(title=title, source=source, url=url, published=pub_date)
        )
        if len(articles) >= limit:
            break
    return articles


def parse_google_rss(xml_text: str, limit: int = 5) -> list[NewsArticle]:
    """Mem-parsing RSS Google News Indonesia sebagai sumber utama/cadangan."""
    root = ET.fromstring(xml_text)
    articles: list[NewsArticle] = []
    for item in root.findall(".//item"):
        raw_title = (item.findtext("title") or "").strip()
        link = (item.findtext("link") or "").strip()
        if not raw_title or not link:
            continue

        source_el = item.find("source")
        source = (
            source_el.text.strip()
            if source_el is not None and source_el.text
            else ""
        )
        title = raw_title
        if not source and " - " in raw_title:
            title_part, source_part = raw_title.rsplit(" - ", 1)
            title = title_part.strip()
            source = source_part.strip()

        pub_date = (item.findtext("pubDate") or "").strip()
        articles.append(
            NewsArticle(
                title=title,
                source=source or "Media Berita",
                url=link,
                published=pub_date,
            )
        )
        if len(articles) >= limit:
            break
    return articles


def _fetch_rss_for_query(
    client: httpx.Client, q: str, limit: int
) -> list[NewsArticle]:
    encoded = quote_plus(q)
    found: list[NewsArticle] = []

    try:
        bing_url = f"https://www.bing.com/news/search?q={encoded}&format=rss&mkt=id-ID"
        resp = client.get(bing_url)
        if resp.status_code == 200 and resp.text.strip():
            found.extend(parse_bing_rss(resp.text, limit=limit))
    except Exception:
        pass

    if len(found) < limit:
        try:
            gnews_url = (
                f"https://news.google.com/rss/search?q={encoded}&hl=id&gl=ID&ceid=ID:id"
            )
            resp = client.get(gnews_url)
            if resp.status_code == 200 and resp.text.strip():
                found.extend(parse_google_rss(resp.text, limit=limit - len(found)))
        except Exception:
            pass

    return found


def crawl_news(query: str, limit: int = 5, timeout: float = 12.0) -> list[NewsArticle]:
    """Melakukan crawling berita otomatis dengan relaksasi query bertahap."""
    candidates = build_query_candidates(query)
    if not candidates:
        return []

    collected: list[NewsArticle] = []
    seen_keys: set[str] = set()

    def _add(items: list[NewsArticle]) -> None:
        for art in items:
            key = re.sub(r"\W+", "", art.title.lower())[:60]
            if key in seen_keys:
                continue
            seen_keys.add(key)
            collected.append(art)
            if len(collected) >= limit:
                break

    with httpx.Client(
        timeout=timeout, follow_redirects=True, headers=DEFAULT_HEADERS
    ) as client:
        for candidate in candidates:
            _add(_fetch_rss_for_query(client, candidate, limit=limit))
            if len(collected) >= limit:
                break

    return collected[:limit]


def format_news_results(query: str, articles: list[NewsArticle]) -> str:
    """Memformat daftar berita hasil crawling agar mudah dibaca di Telegram."""
    search_terms = build_search_query(query) or query.strip()
    if not articles:
        q = quote_plus(search_terms[:150])
        return (
            f"Hasil Crawling Berita (kata kunci: \"{search_terms}\")\n"
            "Belum ditemukan liputan berita yang cocok secara otomatis.\n"
            f"Telusuri manual: https://www.google.com/search?q={q}"
        )

    lines = [f"Berita Terkait yang Ditemukan (\"{search_terms}\"):", ""]
    for idx, art in enumerate(articles, start=1):
        lines.append(f"{idx}. {art.title}")
        meta_line = f"   Sumber: {art.source}"
        if art.published:
            meta_line += f" | {art.published[:16]}"
        lines.append(meta_line)
        lines.append(f"   Link: {art.url}")
    lines.append("")
    lines.append("Silakan buka sumber resmi di atas untuk membandingkan fakta (tabayyun).")
    return "\n".join(lines)
