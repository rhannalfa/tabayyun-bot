from pathlib import Path
from types import SimpleNamespace
import pytest

import bot
from config import Settings
from news_crawler import NewsArticle


def test_build_application_requires_token():
    settings = Settings(
        bot_token="",
        image_model="m1",
        max_file_bytes=20 * 1024 * 1024,
        hf_home=Path("."),
    )
    with pytest.raises(RuntimeError):
        bot.build_application(settings)


@pytest.mark.asyncio
async def test_check_media_rejects_oversized_file():
    replies = []

    class FakeMsg:
        photo = [SimpleNamespace(file_size=25 * 1024 * 1024)]
        document = None
        caption = None

        async def reply_text(self, text):
            replies.append(text)

    update = SimpleNamespace(message=FakeMsg())
    context = SimpleNamespace(
        user_data={},
        bot_data={
            "settings": Settings(
                bot_token="123:ABC",
                image_model="m1",
                max_file_bytes=20 * 1024 * 1024,
                hf_home=Path("."),
            )
        },
    )

    await bot.check_media(update, context)
    assert any("20 MB" in r for r in replies)


@pytest.mark.asyncio
async def test_check_media_identifies_deletes_temp_and_crawls_news(monkeypatch):
    edited = []
    follow_ups = []
    downloaded_paths = []

    class FakeTgFile:
        async def download_to_drive(self, path):
            downloaded_paths.append(Path(path))
            Path(path).write_bytes(b"dummy-media")

    class FakeStatusMsg:
        async def edit_text(self, text):
            edited.append(text)

    class FakeMsg:
        photo = [
            SimpleNamespace(
                file_size=1024,
                get_file=lambda: _async_return(FakeTgFile()),
            )
        ]
        document = None
        caption = "Fatwa MUI sertifikasi halal"

        async def reply_text(self, text):
            if text.startswith("Sedang mengidentifikasi"):
                return FakeStatusMsg()
            follow_ups.append(text)
            return SimpleNamespace()

    async def _async_return(val):
        return val

    monkeypatch.setattr(
        bot,
        "_process_media_sync",
        lambda path, caption, *_args: bot.MediaAnalysisResult(
            report_text=f"IDENT:image:{Path(path).exists()}:{caption}",
            search_query=caption or "",
            top_indication="Realism (88.0%)",
            ocr_text="",
        ),
    )
    monkeypatch.setattr(
        bot,
        "crawl_news",
        lambda query, _limit=5: [
            NewsArticle(
                title="Klarifikasi MUI Soal Sertifikasi Halal",
                source="MUI",
                url="https://mui.or.id/contoh",
            )
        ],
    )

    update = SimpleNamespace(message=FakeMsg())
    context = SimpleNamespace(
        user_data={},
        bot_data={
            "settings": Settings(
                bot_token="123:ABC",
                image_model="m1",
                max_file_bytes=20 * 1024 * 1024,
                hf_home=Path("."),
            )
        },
    )

    await bot.check_media(update, context)
    assert edited == ["IDENT:image:True:Fatwa MUI sertifikasi halal"]
    assert len(follow_ups) == 1
    assert "https://mui.or.id/contoh" in follow_ups[0]
    assert context.user_data["last_media"]["top_indication"] == "Realism (88.0%)"
    assert downloaded_paths[0].exists() is False


@pytest.mark.asyncio
async def test_handle_text_answers_first_then_crawls_news(monkeypatch):
    replies = []

    class FakeMsg:
        text = "Benarkah info awal Ramadan ini?"

        async def reply_text(self, text):
            replies.append(text)

    monkeypatch.setattr(
        bot,
        "crawl_news",
        lambda query, _limit=5: [
            NewsArticle(
                title="Penetapan Awal Ramadan Kemenag",
                source="AntaraNews",
                url="https://www.antaranews.com/ramadan",
            )
        ],
    )

    update = SimpleNamespace(message=FakeMsg())
    context = SimpleNamespace(
        user_data={
            "last_media": {
                "kind": "image",
                "top_indication": "Realism (80.0%)",
                "ocr_text": "",
            }
        }
    )
    await bot.handle_text(update, context)

    assert len(replies) == 2
    assert "Realism (80.0%)" in replies[0]
    assert "https://www.antaranews.com/ramadan" in replies[1]
