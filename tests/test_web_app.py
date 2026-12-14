from fastapi.testclient import TestClient

from forensic import MediaContext
from news_crawler import NewsArticle
import web_app


def test_health_and_index_page():
    client = TestClient(web_app.app)
    health = client.get("/api/health")
    assert health.status_code == 200
    assert health.json()["status"] == "ok"

    home = client.get("/")
    assert home.status_code == 200
    assert "TabayyunBot Web" in home.text


def test_analyze_rejects_unsupported_file():
    client = TestClient(web_app.app)
    res = client.post(
        "/api/analyze",
        files={"file": ("catatan.txt", b"hello", "text/plain")},
    )
    assert res.status_code == 400


def test_analyze_image_and_crawl_endpoints(monkeypatch):
    client = TestClient(web_app.app)

    monkeypatch.setattr(
        web_app,
        "analyze",
        lambda *_args, **_kwargs: [
            {"label": "Realism", "score": 0.84},
            {"label": "Deepfake", "score": 0.16},
        ],
    )
    monkeypatch.setattr(
        web_app,
        "identify_image_context",
        lambda _p, caption="": MediaContext(
            summary=f'Konteks Anda: "{caption}"',
            ocr_text="Jalan Jatinangor ditutup pengecoran",
            search_query=caption or "Jalan Jatinangor ditutup pengecoran",
            has_camera_exif=False,
            is_likely_screenshot=True,
        ),
    )
    monkeypatch.setattr(web_app, "metadata", lambda _p, _k: "Format: PNG, Resolusi: 500x900")
    monkeypatch.setattr(web_app, "sha256", lambda _p: "f" * 64)

    analyze_res = client.post(
        "/api/analyze",
        files={"file": ("contoh.png", b"\x89PNG\r\n\x1a\nfakepng", "image/png")},
        data={"caption": "Info pengecoran jalan Jatinangor"},
    )
    assert analyze_res.status_code == 200
    body = analyze_res.json()
    assert body["kind"] == "image"
    assert body["is_likely_screenshot"] is True
    assert body["sha256"] == "f" * 64
    assert body["scores"][0]["label"] == "Realism"

    monkeypatch.setattr(
        web_app,
        "crawl_news",
        lambda _q, _limit=5: [
            NewsArticle(
                title="Pengecoran Jalan Cileunyi Jatinangor",
                source="ANTARA News",
                url="https://www.antaranews.com/contoh",
                published="2026-12-14",
            )
        ],
    )

    crawl_res = client.post(
        "/api/crawl",
        json={
            "query": "Info pengecoran jalan Jatinangor",
            "ocr_text": body["ocr_text"],
            "last_media": {"kind": "image", "top_indication": body["top_indication"]},
        },
    )
    assert crawl_res.status_code == 200
    crawl_body = crawl_res.json()
    assert "Realism (84.0%)" in crawl_body["answer"]
    assert len(crawl_body["articles"]) == 1
    assert crawl_body["articles"][0]["url"] == "https://www.antaranews.com/contoh"
