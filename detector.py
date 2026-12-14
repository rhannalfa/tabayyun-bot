"""Modul inferensi model pralatih untuk deteksi indikasi manipulasi gambar."""

from functools import lru_cache
from pathlib import Path
from typing import Any

from config import DEFAULT_IMAGE_MODEL, configure_hf_cache

# Pastikan HF_HOME disetel sebelum mengimpor transformers
configure_hf_cache()

REAL_TOKENS = ("real", "realism", "bonafide", "bona-fide", "human", "authentic", "original")
FAKE_TOKENS = ("fake", "deepfake", "spoof", "synthetic", "ai", "generated", "manipulated")


@lru_cache(maxsize=2)
def load(task: str, model_id: str) -> Any:
    """Memuat pipeline HuggingFace secara malas (lazy) dan menyimpannya di cache."""
    from transformers import pipeline

    return pipeline(task, model=model_id)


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
    kind: str = "image",
    *,
    image_model: str = DEFAULT_IMAGE_MODEL,
) -> list[dict[str, Any]]:
    """Menganalisis media gambar dan mengembalikan skor indikasi terurut."""
    if kind != "image":
        raise ValueError(f"Jenis media tidak didukung (khusus gambar): {kind}")

    clf = load("image-classification", image_model)
    results = clf(str(path))

    return sorted(
        [{"label": str(r["label"]), "score": float(r["score"])} for r in results],
        key=lambda item: item["score"],
        reverse=True,
    )
