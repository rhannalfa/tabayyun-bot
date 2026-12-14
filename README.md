# TabayyunBot (Telegram Bot & Web App)

Sistem verifikasi awal gambar, *screenshot*, dan poster dakwah berbasis **Tabayyun (QS. Al-Hujurat: 6)** dan **Hifz al-Irdh**.

> **Catatan Penting:** Hasil analisis model AI adalah **indikasi awal**, bukan vonis asli atau palsu.

## Fitur Utama

- **Website (`web_app.py` + `static/`) & Telegram Bot (`bot.py`):** Unggah gambar (`JPG`, `PNG`, `WEBP`, maks. 20 MB), pratinjau langsung, grafik skor AI, dan kolom tanya-jawab berita.
- **Deteksi Gambar AI (`detector.py`):** Menggunakan model `prithivMLmods/deepfake-detector-model-v1`.
- **OCR Konteks & Deteksi Pola Pencatutan (`forensic.py`):** Membaca teks *screenshot*/poster via `RapidOCR`, membersihkan *noise* antarmuka sosial media, memecah kata menempel, dan memberi peringatan khusus bila gambar terindikasi pola pencatutan tokoh / giveaway palsu.
- **Crawling Berita Otomatis (`news_crawler.py`):** Mencari berita terkait dari Bing News RSS (URL penerbit langsung) dan Google News RSS Indonesia.
- **Forensik & Zero-Retention:** Ekstraksi EXIF Pillow dan `SHA-256` *streaming*; berkas hanya diproses di direktori temporer lalu langsung dihapus.

## Cara Menjalankan

### Website (`http://localhost:8000`)
```powershell
cd e:\rhan\ICT\tabayyun-bot
.\.venv\Scripts\python.exe web_app.py
```

### Telegram Bot
Salin `.env.example` menjadi `.env`, isi `BOT_TOKEN` dari `@BotFather`, lalu jalankan:
```powershell
.\.venv\Scripts\python.exe bot.py
```

### Pengujian & Evaluasi Dataset Gambar
```powershell
.\.venv\Scripts\python.exe -m pytest -v
.\.venv\Scripts\python.exe evaluate.py --dataset dataset --output evaluation_results/metrics.json
```
