from report import TELEGRAM_MAX_LEN, format_report


def test_format_report_contains_tabayyun_disclaimer():
    text = format_report(
        results=[{"label": "Realism", "score": 0.85}, {"label": "Deepfake", "score": 0.15}],
        meta_info="Format: JPEG, Resolusi: 800x600",
        digest="a" * 64,
        links="https://toolbox.google.com/factcheck/explorer/search/uji",
        kind="image",
        is_likely_screenshot=True,
    )
    assert "Indikasi model AI:" in text
    assert "85.0%" in text
    assert "screenshot/poster berteks" in text
    assert "BUKAN vonis" in text
    assert len(text) <= TELEGRAM_MAX_LEN


def test_format_report_truncates_safely_within_telegram_limit():
    long_meta = "X" * 6000
    text = format_report(
        results=[{"label": "Deepfake", "score": 0.91}],
        meta_info=long_meta,
        digest="b" * 64,
        links="https://www.google.com/search?q=uji",
        kind="audio",
    )
    assert len(text) <= TELEGRAM_MAX_LEN
    assert "BUKAN vonis" in text
