import pytest
import detector


def test_normalize_label():
    assert detector.normalize_label("Deepfake") == "fake"
    assert detector.normalize_label("SPOOF") == "fake"
    assert detector.normalize_label("Realism") == "real"
    assert detector.normalize_label("bonafide") == "real"
    assert detector.normalize_label("other") == "unknown"


def test_analyze_sorts_results_and_validates_kind(monkeypatch, tmp_path):
    img = tmp_path / "sample.png"
    img.write_bytes(b"fake-bytes")

    def fake_load(task, _model_id):
        assert task == "image-classification"
        return lambda _inp: [
            {"label": "Realism", "score": 0.21},
            {"label": "Deepfake", "score": 0.79},
        ]

    monkeypatch.setattr(detector, "load", fake_load)
    res = detector.analyze(img, "image")
    assert res[0]["label"] == "Deepfake"
    assert res[0]["score"] == pytest.approx(0.79)
    assert res[1]["label"] == "Realism"

    with pytest.raises(ValueError):
        detector.analyze(img, "video")
