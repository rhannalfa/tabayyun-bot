"""Konfigurasi terpusat untuk TabayyunBot."""

from dataclasses import dataclass
import os
from pathlib import Path
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent
DEFAULT_IMAGE_MODEL = "prithivMLmods/deepfake-detector-model-v1"
DEFAULT_AUDIO_MODEL = "Gustking/wav2vec2-large-xlsr-deepfake-audio-classification"


def configure_hf_cache() -> Path:
    """Memastikan cache HuggingFace berada di direktori proyek bila belum disetel."""
    hf_home = os.environ.get("HF_HOME")
    if hf_home:
        cache_path = Path(hf_home)
        if not cache_path.is_absolute():
            cache_path = (BASE_DIR / cache_path).resolve()
    else:
        cache_path = (BASE_DIR / ".cache" / "huggingface").resolve()

    cache_path.mkdir(parents=True, exist_ok=True)
    os.environ["HF_HOME"] = str(cache_path)
    return cache_path


@dataclass(frozen=True)
class Settings:
    bot_token: str
    image_model: str
    audio_model: str
    max_file_bytes: int
    hf_home: Path


def load_settings(env_file: Path | None = None) -> Settings:
    """Memuat pengaturan dari file .env dan environment variables."""
    target_env = env_file or (BASE_DIR / ".env")
    if target_env.exists():
        load_dotenv(target_env, override=False)

    hf_home = configure_hf_cache()
    max_mb = int(os.environ.get("MAX_FILE_MB", "20"))
    return Settings(
        bot_token=os.environ.get("BOT_TOKEN", "").strip(),
        image_model=os.environ.get("IMAGE_MODEL", DEFAULT_IMAGE_MODEL).strip(),
        audio_model=os.environ.get("AUDIO_MODEL", DEFAULT_AUDIO_MODEL).strip(),
        max_file_bytes=max_mb * 1024 * 1024,
        hf_home=hf_home,
    )
