from evaluate import collect_samples, compute_metrics, evaluate_dataset, format_markdown_table


def test_collect_samples_and_evaluate_dataset(tmp_path):
    (tmp_path / "image" / "real").mkdir(parents=True)
    (tmp_path / "image" / "fake").mkdir(parents=True)
    (tmp_path / "audio" / "real").mkdir(parents=True)
    (tmp_path / "audio" / "fake").mkdir(parents=True)

    (tmp_path / "image" / "real" / "r1.jpg").write_bytes(b"1")
    (tmp_path / "image" / "real" / "r2.png").write_bytes(b"2")
    (tmp_path / "image" / "fake" / "f1.jpg").write_bytes(b"3")
    (tmp_path / "image" / "fake" / "f2.jpg").write_bytes(b"4")
    (tmp_path / "audio" / "real" / "a1.wav").write_bytes(b"5")
    (tmp_path / "audio" / "fake" / "a2.ogg").write_bytes(b"6")

    samples = collect_samples(tmp_path, target_kind="all")
    assert len(samples) == 6

    def fake_analyzer(path, _kind):
        # f2 sengaja diprediksi salah agar metrik non-trivial teruji
        if path.name == "f2.jpg":
            return [{"label": "Realism", "score": 0.6}]
        if "fake" in path.parts:
            return [{"label": "Deepfake", "score": 0.9}]
        return [{"label": "Realism", "score": 0.95}]

    metrics = evaluate_dataset(tmp_path, target_kind="all", analyzer_fn=fake_analyzer)
    img_m = metrics["image"]
    assert img_m.tp == 1
    assert img_m.fp == 0
    assert img_m.tn == 2
    assert img_m.fn == 1
    assert img_m.accuracy == 0.75
    assert img_m.precision == 1.0
    assert img_m.recall == 0.5

    aud_m = metrics["audio"]
    assert aud_m.accuracy == 1.0

    table = format_markdown_table(metrics)
    assert "| Gambar |" in table
    assert "| Suara |" in table


def test_compute_metrics_empty():
    m = compute_metrics("image", [])
    assert m.evaluated == 0
    assert m.accuracy == 0.0
    assert m.f1 == 0.0
