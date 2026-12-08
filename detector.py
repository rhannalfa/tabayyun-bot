"""Modul inferensi model pralatih untuk deteksi indikasi manipulasi gambar dan suara."""

from functools import lru_cache
import os
from pathlib import Path
from typing import Any

from config import (
    DEFAULT_AUDIO_MODEL,
    DEFAULT_IMAGE_MODEL,
    configure_hf_cache,
)

# Pastikan HF_HOME disetel sebelum mengimpor transformers
configure_hf_cache()

REAL_TOKENS = ("real", "realism", "bonafide", "bona-fide", "human", "authentic", "original")
FAKE_TOKENS = ("fake", "deepfake", "spoof", "synthetic", "ai", "generated", "manipulated")


def _ensure_ffmpeg_on_path() -> None:
    """Menambahkan biner ffmpeg bawaan imageio-ffmpeg ke PATH jika ffmpeg belum ada."""
    try:
        import imageio_ffmpeg

        ffmpeg_exe = Path(imageio_ffmpeg.get_ffmpeg_exe())
        if ffmpeg_exe.exists():
            bin_dir = str(ffmpeg_exe.parent)
            current_path = os.environ.get("PATH", "")
            if bin_dir not in current_path.split(os.pathsep):
                os.environ["PATH"] = f"{bin_dir}{os.pathsep}{current_path}"
    except Exception:
        pass


@lru_cache(maxsize=4)
def load(task: str, model_id: str) -> Any:
    """Memuat pipeline HuggingFace secara malas (lazy) dan menyimpannya di cache."""
    if task == "audio-classification":
        _ensure_ffmpeg_on_path()

    from transformers import pipeline

    return pipeline(task, model=model_id)


def _read_audio_input(path: str | Path) -> Any:
    """Membaca audio via soundfile bila didukung agar tidak bergantung pada ffmpeg eksternal."""
    try:
        import numpy as np
        import soundfile as sf

        data, sr = sf.read(str(path), dtype="float32", always_2d=False)
        if hasattr(data, "ndim") and data.ndim > 1:
            data = np.mean(data, axis=1)
        return {"raw": np.asarray(data, dtype="float32"), "sampling_rate": int(sr)}
    except Exception:
        return str(path)


def normalize_label(raw_label: str) -> str:
    """Menyeragamkan label keluaran model menjadi 'real', 'fake', atau 'unknown'."""
    lower = (raw_label or "").strip().lower()
    if any(tok in lower for tok in FAKE_TOKENS):
        return "fake"
    if any(tok in lower for tok in REAL_TOKENS):
        return "real"
    return "unknown"


def analyze(
    path: str | Path,
    kind: str,
    *,
    image_model: str = DEFAULT_IMAGE_MODEL,
    audio_model: str = DEFAULT_AUDIO_MODEL,
) -> list[dict[str, Any]]:
    """Menganalisis media gambar atau suara dan mengembalikan skor terurut."""
    if kind == "image":
        clf = load("image-classification", image_model)
        results = clf(str(path))
    elif kind == "audio":
        clf = load("audio-classification", audio_model)
        audio_input = _read_audio_input(path)
        results = clf(audio_input)
    else:
        raise ValueError(f"Jenis media tidak didukung: {kind}")

    return sorted(
        [{"label": str(r["label"]), "score": float(r["score"])} for r in results],
        key=lambda item: item["score"],
        reverse=True,
    )
