# TabayyunBot (Telegram Bot & Web App)

Sistem pemeriksaan awal indikasi manipulasi gambar dan suara (*deepfake*), ekstraksi forensik & konteks OCR, serta *crawling* berita otomatis berbasis prinsip **Tabayyun (QS. Al-Hujurat: 6)** dan **Hifz al-Irdh**.

> **Catatan Penting:** Hasil analisis model AI adalah **indikasi awal**, bukan vonis asli atau palsu.

## Fitur Utama

- **Dua Antarmuka Lengkap:**
  - **Website (`web_app.py` + `static/`):** Unggah gambar/screenshot/audio tanpa kompresi paksa, pratinjau media, grafik skor AI, tombol salin SHA-256, serta kolom tanya-jawab & *crawling* berita.
  - **Telegram Bot (`bot.py`):** Perintah `/start`, `/help`, `/tentang`, pemeriksaan foto/dokumen/voice note/audio, serta percakapan konteks lanjutan.
- **Deteksi Gambar & Suara (AI):** Menggunakan `prithivMLmods/deepfake-detector-model-v1` (gambar) dan `Gustking/wav2vec2-large-xlsr-deepfake-audio-classification` (suara).
- **Identifikasi Konteks Gambar (Caption + OCR):** Membaca teks langsung pada *screenshot* via `RapidOCR`, membersihkan *noise* antarmuka media sosial, memecah kata menempel, dan memberi catatan visual khusus bila gambar terdeteksi sebagai *screenshot*.
- **Crawling Berita Otomatis (`news_crawler.py`):** Mencari berita terkait di media Indonesia melalui Bing News RSS (URL penerbit langsung) dan Google News RSS dengan relaksasi kueri bertahap.
- **Forensik Ringan & Privasi Zero-Retention:** Ekstraksi EXIF Pillow / metadata audio (`ffprobe` / `soundfile`) dan `SHA-256` *streaming*; file media hanya diproses di direktori temporer lalu langsung dihapus.

## Struktur Folder

```text
tabayyun-bot/
├── bot.py                          # Telegram Bot polling & alur tanya-jawab
├── web_app.py                      # Backend FastAPI untuk antarmuka website
├── static/                         # Frontend Web (index.html, styles.css, app.js)
├── config.py                       # Konfigurasi .env, cache HuggingFace, batas ukuran file
├── detector.py                     # Pipeline model gambar & suara + normalisasi label
├── forensic.py                     # SHA-256, metadata EXIF/audio, OCR bersih & deteksi screenshot
├── news_crawler.py                 # Crawler berita otomatis (Bing News RSS & Google News RSS)
├── report.py                       # Formatter laporan indikasi & jawaban kontekstual
├── evaluate.py                     # Evaluasi accuracy, precision, recall, F1 & latensi dataset
├── cli.py                          # Pengujian lokal via terminal tanpa token Telegram
├── Dockerfile                      # Konfigurasi container untuk deploy gratis (port 7860)
├── docs/
│   ├── DEPLOY_GRATIS.md            # Panduan deploy gratis ke Hugging Face Spaces
│   ├── LAPORAN_ILMIAH_TABAYYUNBOT.md # Draf lengkap laporan ilmiah format IEEE
│   └── NASKAH_VIDEO_DEMO.md        # Panduan & skrip video demo YouTube (7–10 menit)
├── dataset/
│   ├── image/{real,fake}/
│   └── audio/{real,fake}/
├── tests/                          # Suite pengujian otomatis pytest
├── requirements.txt
├── pyproject.toml
└── .env.example
```

## Cara Menjalankan Secara Lokal

### 1. Website (`TabayyunBot Web`)

```powershell
cd e:\rhan\ICT\tabayyun-bot
.\.venv\Scripts\python.exe web_app.py
```

Buka browser di `http://localhost:8000`.

### 2. Telegram Bot (`bot.py`)

Salin `.env.example` menjadi `.env`, isi `BOT_TOKEN` dari `@BotFather`, lalu jalankan:

```powershell
.\.venv\Scripts\python.exe bot.py
```

### 3. Deploy Website Gratis ke Publik

Ikuti panduan langkah demi langkah di [docs/DEPLOY_GRATIS.md](docs/DEPLOY_GRATIS.md) menggunakan **Hugging Face Spaces (Docker SDK — Free 16 GB RAM)** dan [Dockerfile](Dockerfile).

### 4. Pengujian Otomatis & Evaluasi Dataset

```powershell
.\.venv\Scripts\python.exe -m pytest -v
.\.venv\Scripts\python.exe evaluate.py --dataset dataset --output evaluation_results/metrics.json
```
