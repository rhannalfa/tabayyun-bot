# TabayyunBot

Bot Telegram untuk membantu pemeriksaan awal gambar dan suara yang diduga hasil manipulasi/sintetis (deepfake), dibangun dengan prinsip **Tabayyun (QS. Al-Hujurat: 6)** dan **Hifz al-Irdh**.

> **Catatan Penting:** Hasil bot adalah **indikasi awal**, bukan vonis asli atau palsu.

## Fitur Utama

- **Deteksi Gambar & Suara (AI):** Menggunakan model pralatih HuggingFace (`prithivMLmods/deepfake-detector-model-v1` untuk gambar dan `Gustking/wav2vec2-large-xlsr-deepfake-audio-classification` untuk suara).
- **Identifikasi Konteks Gambar (Caption + OCR):** Menggabungkan *caption* pengguna, teks yang terbaca langsung pada gambar/screenshot melalui `RapidOCR`, serta petunjuk EXIF kamera/editor.
- **Crawling Berita Otomatis:** Menggantikan tautan pencarian statis dengan *crawling* berita otomatis dari Bing News RSS (URL penerbit langsung) dan Google News RSS Indonesia, baik setelah kirim gambar maupun saat pengguna bertanya/memasukkan konteks lewat chat.
- **Forensik Ringan:** Ekstraksi metadata EXIF gambar (Pillow), metadata audio (`ffprobe` / `soundfile`), serta sidik jari `SHA-256` *streaming*.
- **Privasi & Pemrosesan Sementara:** Media diproses di `tempfile.TemporaryDirectory()` dan otomatis terhapus dari server bot begitu laporan selesai dikirim.

## Struktur Folder

```text
tabayyun-bot/
├── bot.py              # Alur Telegram Bot (identifikasi gambar+konteks, tanya jawab, crawling berita)
├── config.py           # Konfigurasi .env & lokasi cache HuggingFace
├── detector.py         # Pipeline model gambar & suara + normalisasi label
├── forensic.py         # SHA-256, metadata Pillow/ffprobe/soundfile, OCR konteks gambar
├── news_crawler.py     # Crawler berita otomatis (Bing News RSS & Google News RSS)
├── report.py           # Penyusun laporan indikasi & jawaban kontekstual
├── evaluate.py         # Pengujian akurasi & latensi pada dataset/real dan dataset/fake
├── cli.py              # CLI lokal untuk pemeriksaan file tanpa token Telegram
├── dataset/
│   ├── image/{real,fake}/
│   └── audio/{real,fake}/
├── tests/              # Suite pengujian pytest
├── requirements.txt
└── .env.example
```

## Cara Menjalankan

```powershell
cd e:\rhan\ICT\tabayyun-bot
.\.venv\Scripts\python.exe bot.py
```

Jalankan pengujian otomatis:

```powershell
.\.venv\Scripts\python.exe -m pytest -v
```
