# Naskah & Panduan Video Demonstrasi YouTube (7–10 Menit)

**Ketentuan Pengumpulan:**
- Durasi: 7–10 menit (resolusi minimal 720p/1080p, suara jelas).
- Publikasi YouTube: Wajib **Public** atau **Unlisted** (JANGAN diatur *Private* agar Bapak/dosen bisa menilai).

---

## Susunan Segmen Video

### 1. Pembukaan & Latar Belakang (00:00 – 01:30)
- Perkenalkan seluruh anggota tim, peran masing-masing, serta judul proyek (**TabayyunBot — Topik C, ICT dan Islam TA 2026/2027**).
- Jelaskan masalah nyata: maraknya gambar rekayasa, *screenshot* manipulatif, dan kloning suara tokoh dakwah yang memicu fitnah dan *namimah*.
- Paparkan landasan syariah: **QS. Al-Hujurat: 6** (*tabayyun* / memeriksa kebenaran berita), **Hifz al-Irdh** (menjaga kehormatan, file tidak disimpan permanen, tidak melabeli orang), serta larangan *namimah* dan fitnah.

### 2. Penjelasan Arsitektur & Teknologi (01:30 – 03:00)
- Tampilkan diagram alur dari [README.md](../README.md) dan struktur repository GitHub (`bot.py`, `web_app.py`, `detector.py`, `forensic.py`, `news_crawler.py`, `report.py`, `evaluate.py`).
- Jelaskan peran masing-masing komponen:
  - Model AI gambar (`prithivMLmods/deepfake-detector-model-v1`) dan suara (`Gustking/wav2vec2-large-xlsr-deepfake-audio-classification`).
  - Forensik digital: Pillow EXIF, `ffprobe`/`soundfile`, hash `SHA-256`, serta pembersih konteks OCR `RapidOCR`.
  - Crawler berita otomatis via Bing News RSS & Google News RSS.

### 3. Demo Langsung Website Publik (03:00 – 05:30)
- Buka link website yang sudah di-deploy di browser.
- **Skenario 1 — Upload Foto/Gambar Asli + Caption:** Tunjukkan pratinjau, skor AI, EXIF metadata, tombol salin SHA-256, jawaban konteks, dan daftar link berita hasil crawling.
- **Skenario 2 — Upload Screenshot Media Sosial Tanpa Caption:** Tunjukkan sistem otomatis membaca teks utama via OCR (membersihkan jam/username UI), menambahkan catatan visual khusus *screenshot*, dan mencari berita terkait.
- **Skenario 3 — Tanya Jawab Konteks Langsung & Uji Audio:** Ketik pertanyaan di kolom "Tanya Jawab & Crawling Berita", tunjukkan bot menjawab dulu lalu menarik berita terkait; lalu uji unggah rekaman suara (`.wav`/`.ogg`).

### 4. Demo Bot Telegram & Pengujian Otomatis (05:30 – 07:30)
- Tunjukkan pengiriman foto/voice note ke bot Telegram secara langsung (`bot.py`).
- Buka terminal dan jalankan `pytest -v` untuk memperlihatkan seluruh 20+ unit & integration test lulus, serta jalankan `python evaluate.py` jika dataset tim sudah diisi.

### 5. Keterbatasan, Etika & Penutup (07:30 – 08:30)
- Tekankan kembali keterbatasan sistem: skor AI **bukan vonis**, *screenshot* terkompresi dapat memengaruhi skor, dan pengguna tetap wajib melakukan *tabayyun* ke sumber resmi.
- Tutup dengan ringkasan link GitHub, link website, dan salam.
