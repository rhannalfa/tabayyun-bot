"""Skrip evaluasi akurasi, precision, recall, F1, confusion matrix, dan latensi TabayyunBot."""

import argparse
from dataclasses import asdict, dataclass
import json
from pathlib import Path
import time
from typing import Callable

from config import load_settings
from detector import analyze, normalize_label
from forensic import detect_media_kind


@dataclass(frozen=True)
class EvalSample:
    path: Path
    kind: str
    ground_truth: str  # "real" atau "fake"


@dataclass(frozen=True)
class EvalMetrics:
    media: str
    total: int
    evaluated: int
    errors: int
    tp: int
    fp: int
    tn: int
    fn: int
    accuracy: float
    precision: float
    recall: float
    f1: float
    avg_latency_ms: float


def collect_samples(dataset_dir: Path, target_kind: str = "all") -> list[EvalSample]:
    """Mengumpulkan berkas uji dari struktur dataset/{image,audio}/{real,fake} atau dataset/{real,fake}."""
    samples: list[EvalSample] = []
    if not dataset_dir.exists():
        return samples

    candidate_roots: list[tuple[Path, str | None]] = [
        (dataset_dir / "image", "image"),
        (dataset_dir / "audio", "audio"),
        (dataset_dir, None),
    ]

    seen_paths: set[Path] = set()
    for root, fixed_kind in candidate_roots:
        if not root.exists():
            continue
        for label in ("real", "fake"):
            label_dir = root / label
            if not label_dir.is_dir():
                continue
            for file_path in sorted(label_dir.rglob("*")):
                if not file_path.is_file() or file_path.name.startswith("."):
                    continue
                resolved = file_path.resolve()
                if resolved in seen_paths:
                    continue
                kind = fixed_kind or detect_media_kind(file_path)
                if kind not in ("image", "audio"):
                    continue
                if target_kind != "all" and kind != target_kind:
                    continue
                seen_paths.add(resolved)
                samples.append(EvalSample(path=file_path, kind=kind, ground_truth=label))

    return samples


def compute_metrics(
    media: str,
    predictions: list[tuple[str, str, float]],
    errors: int = 0,
) -> EvalMetrics:
    """Menghitung metrik evaluasi biner dengan kelas positif 'fake'."""
    tp = fp = tn = fn = 0
    latencies: list[float] = []

    for truth, pred, elapsed_ms in predictions:
        latencies.append(elapsed_ms)
        if truth == "fake" and pred == "fake":
            tp += 1
        elif truth == "real" and pred == "fake":
            fp += 1
        elif truth == "real" and pred == "real":
            tn += 1
        elif truth == "fake" and pred == "real":
            fn += 1

    evaluated = tp + fp + tn + fn
    accuracy = (tp + tn) / evaluated if evaluated else 0.0
    precision = tp / (tp + fp) if (tp + fp) else 0.0
    recall = tp / (tp + fn) if (tp + fn) else 0.0
    f1 = (2 * precision * recall / (precision + recall)) if (precision + recall) else 0.0
    avg_latency = (sum(latencies) / len(latencies)) if latencies else 0.0

    return EvalMetrics(
        media=media,
        total=len(predictions) + errors,
        evaluated=evaluated,
        errors=errors,
        tp=tp,
        fp=fp,
        tn=tn,
        fn=fn,
        accuracy=round(accuracy, 4),
        precision=round(precision, 4),
        recall=round(recall, 4),
        f1=round(f1, 4),
        avg_latency_ms=round(avg_latency, 2),
    )


def evaluate_dataset(
    dataset_dir: Path,
    target_kind: str = "all",
    analyzer_fn: Callable[[Path, str], list[dict]] | None = None,
) -> dict[str, EvalMetrics]:
    """Menjalankan evaluasi untuk gambar dan/atau suara pada dataset uji."""
    settings = load_settings()
    run_analyze = analyzer_fn or (
        lambda p, k: analyze(
            p,
            k,
            image_model=settings.image_model,
            audio_model=settings.audio_model,
        )
    )

    samples = collect_samples(dataset_dir, target_kind=target_kind)
    grouped: dict[str, list[tuple[str, str, float]]] = {"image": [], "audio": []}
    errors: dict[str, int] = {"image": 0, "audio": 0}

    for sample in samples:
        start = time.perf_counter()
        try:
            res = run_analyze(sample.path, sample.kind)
            elapsed_ms = (time.perf_counter() - start) * 1000.0
            top_label = normalize_label(res[0]["label"]) if res else "unknown"
            if top_label not in ("real", "fake"):
                errors[sample.kind] += 1
                continue
            grouped[sample.kind].append((sample.ground_truth, top_label, elapsed_ms))
        except Exception:
            errors[sample.kind] += 1

    output: dict[str, EvalMetrics] = {}
    for kind in ("image", "audio"):
        if target_kind in ("all", kind):
            output[kind] = compute_metrics(kind, grouped[kind], errors=errors[kind])
    return output


def format_markdown_table(metrics_map: dict[str, EvalMetrics]) -> str:
    """Menghasilkan tabel Markdown siap salin untuk laporan IEEE / README."""
    lines = [
        "| Media | Sampel | Accuracy | Precision | Recall | F1 | Latensi Rata-rata |",
        "|---|---:|---:|---:|---:|---:|---:|",
    ]
    label_map = {"image": "Gambar", "audio": "Suara"}
    for kind, m in metrics_map.items():
        lines.append(
            f"| {label_map.get(kind, kind)} | {m.evaluated} | "
            f"{m.accuracy:.2%} | {m.precision:.2%} | {m.recall:.2%} | {m.f1:.2%} | "
            f"{m.avg_latency_ms:.1f} ms |"
        )
    return "\n".join(lines)


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Evaluasi akurasi dan latensi model TabayyunBot pada dataset uji."
    )
    parser.add_argument(
        "--dataset",
        type=Path,
        default=Path(__file__).resolve().parent / "dataset",
        help="Path folder dataset berisi real/ dan fake/ (default: ./dataset)",
    )
    parser.add_argument(
        "--media",
        choices=("all", "image", "audio"),
        default="all",
        help="Jenis media yang dievaluasi",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=None,
        help="Opsional: simpan hasil metrik ke file JSON",
    )
    args = parser.parse_args()

    results = evaluate_dataset(args.dataset, target_kind=args.media)
    print(format_markdown_table(results))
    print()
    for kind, m in results.items():
        print(
            f"[{kind.upper()}] Confusion Matrix -> "
            f"TP={m.tp}, FP={m.fp}, TN={m.tn}, FN={m.fn}, Error={m.errors}"
        )

    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(
            json.dumps({k: asdict(v) for k, v in results.items()}, indent=2),
            encoding="utf-8",
        )
        print(f"Hasil evaluasi disimpan ke {args.output}")


if __name__ == "__main__":
    main()
