# TabayyunBot: Sistem Verifikasi Awal Indikasi Manipulasi Gambar dan Suara Berbasis Kecerdasan Buatan, Forensik Digital, dan Crawling Berita Otomatis

**Tugas Besar ICT dan Islam — Topik C (TA 2026/2027)**  
Program Studi Teknik Informatika  

**Tim Penyusun:**
- `[Nama Anggota 1 / NIM]` — *Project Leader & Sharia Compliance Analyst*
- `[Nama Anggota 2 / NIM]` — *Lead Software / AI Engineer*
- `[Nama Anggota 3 / NIM]` — *Data Engineer & QA*
- `[Nama Anggota 4 / NIM]` — *UI/UX & Technical Writer*

**Tautan Artefak:**
- Repository GitHub: https://github.com/rhannalfa/tabayyun-bot
- Website Terpublikasi: `[Isi URL Space/Hosting setelah deploy]`
- Video Demonstrasi YouTube: `[Isi URL YouTube Public/Unlisted]`

---

## Abstrak

Penyebaran gambar rekayasa, *screenshot* manipulatif, dan kloning suara (*deepfake audio*) di media sosial maupun aplikasi pesan instan berpotensi memicu fitnah, *namimah*, dan pencemaran nama baik. Penelitian dan pengembangan ini menghasilkan **TabayyunBot**, sebuah sistem berbasis web dan bot Telegram yang membantu pengguna melakukan verifikasi awal (*tabayyun*) sebelum menyebarkan suatu media. Sistem memadukan empat lapisan pemeriksaan: (1) klasifikasi indikasi media sintetis menggunakan model pralatih `prithivMLmods/deepfake-detector-model-v1` (gambar) dan `Gustking/wav2vec2-large-xlsr-deepfake-audio-classification` (suara), (2) ekstraksi konteks gambar otomatis melalui *Optical Character Recognition* (`RapidOCR`) dengan penyaringan *noise* antarmuka media sosial, (3) analisis forensik ringan berupa metadata EXIF/audio serta sidik jari `SHA-256`, dan (4) *crawling* berita otomatis melalui umpan RSS Bing News dan Google News Indonesia dengan mekanisme relaksasi kueri bertahap. Sistem menerapkan prinsip *zero-retention* dengan memproses berkas di direktori temporer dan langsung menghapusnya setelah analisis selesai, serta menekankan bahwa skor model merupakan **indikasi awal, bukan vonis mutlak**. Pengujian fungsional dan unit menggunakan `pytest` mencatat seluruh skenario antarmuka bot, web API, forensik, OCR, dan *crawler* berita berjalan sesuai rancangan.

**Kata Kunci:** *Tabayyun*, *Deepfake Detection*, Forensik Digital, *OCR*, *News Crawling*, *Hifz al-Irdh*, FastAPI, Telegram Bot.

---

## Abstract

The rapid circulation of manipulated images, misleading screenshots, and synthetic voice clones (*deepfake audio*) on social media and instant messaging platforms poses severe risks of slander (*fitnah*), talebearing (*namimah*), and character assassination. This project presents **TabayyunBot**, a dual-interface verification assistant (Telegram Bot and Web Application) designed to encourage preliminary verification (*tabayyun*) prior to sharing digital media. The system integrates four verification layers: (1) deepfake indication scoring via pre-trained Transformer models (`prithivMLmods/deepfake-detector-model-v1` for images and `Gustking/wav2vec2-large-xlsr-deepfake-audio-classification` for audio), (2) automated visual context extraction using `RapidOCR` enhanced with social-media UI noise filtering and glued-word splitting, (3) lightweight digital forensics using EXIF/audio metadata inspection and streaming `SHA-256` digests, and (4) automated Indonesian news crawling via Bing News RSS and Google News RSS with progressive query relaxation. Following the Islamic ethical principle of *Hifz al-Irdh* and data minimization, uploaded files are processed strictly inside ephemeral temporary directories and deleted immediately after analysis, while model outputs are explicitly framed as **preliminary indicators rather than definitive verdicts**.

**Keywords:** *Tabayyun*, Deepfake Detection, Digital Forensics, OCR, News Crawling, *Hifz al-Irdh*, FastAPI, Telegram Bot.

---

## I. Pendahuluan

### A. Latar Belakang
Perkembangan kecerdasan buatan generatif memudahkan pembuatan citra rekayasa maupun tiruan suara tokoh publik dalam waktu singkat. Di masyarakat, informasi visual dan audio sering dipercaya begitu saja dan diteruskan (*forward*) berantai melalui grup percakapan tanpa verifikasi silang. Praktik penyebaran informasi yang belum teruji kebenarannya bertentangan dengan nilai etika informasi dalam Islam serta berpotensi menimbulkan fitnah, *namimah* (adu domba), dan rusaknya kehormatan seseorang.

Di sisi lain, alat pemeriksa *deepfake* yang tersedia secara umum sering kali hanya menampilkan angka probabilitas mentah ("Fake" vs "Real") tanpa konteks berita, tanpa metadata teknis, dan tanpa penyesuaian terhadap karakteristik gambar *screenshot* media sosial. Pengguna awam dapat keliru menganggap tangkapan layar (*screenshot*) berita asli sebagai konten palsu hanya karena model deteksi melihat elemen antarmuka aplikasi.

### B. Rumusan Masalah
Berdasarkan latar belakang tersebut, rumusan masalah dalam tugas besar ini adalah:
1. Bagaimana merancang sistem (bot Telegram dan aplikasi web) yang menganalisis indikasi manipulasi gambar dan suara sekaligus mengekstrak konteks forensiknya?
2. Bagaimana mengintegrasikan ekstraksi teks pada gambar (OCR) dan *crawling* berita otomatis agar pengguna memperoleh tautan sumber resmi yang relevan?
3. Bagaimana mengukur kinerja model deteksi pada data uji serta menerapkan prinsip *tabayyun* dan *Hifz al-Irdh* dalam desain penyampaian laporan dan penyimpanan data?

### C. Tujuan dan Ruang Lingkup
Tujuan proyek ini adalah membangun sistem verifikasi awal media **TabayyunBot** (antarmuka Telegram dan Website) yang:
- Memberikan skor indikasi berbasis AI untuk berkas gambar (`JPG`, `PNG`, `WEBP`) dan suara (`WAV`, `MP3`, `OGG`, `FLAC`, `M4A`) hingga batas 20 MB.
- Mengekstrak metadata teknis (EXIF/audio), sidik jari kriptografis `SHA-256`, serta konteks teks gambar via OCR.
- Melakukan *crawling* berita otomatis berbahasa Indonesia sebagai bahan verifikasi silang.
- Menjaga privasi pengguna dengan menghapus file sementara segera setelah laporan selesai disusun.

Ruang lingkup versi ini tidak mencakup pemrosesan video penuh maupun integrasi langsung ke WhatsApp.

---

## II. Landasan Teori dan Perspektif Islam

### A. Landasan Syariah (Digital Amanah)
> *Catatan verifikasi: Tim wajib memverifikasi langsung redaksi ayat/tafsir ke mushaf atau kitab tafsir rujukan sebelum pencetakan akhir.*

1. **QS. Al-Hujurat: 6 (*Tabayyun*):** Perintah untuk meneliti dan memeriksa kebenaran berita yang dibawa pihak yang belum terverifikasi sebelum mengambil kesimpulan atau bertindak sehingga tidak menimpakan mudarat kepada suatu kaum. Dalam sistem, prinsip ini diterapkan dengan menyajikan hasil AI sebagai **indikasi awal (bukan vonis)** dan langsung menyediakan artikel berita pembanding dari media arus utama.
2. ***Hifz al-Irdh* (Menjaga Kehormatan):** Perlindungan terhadap martabat individu agar tidak dituduh atau dipermalukan oleh sistem otomatis. Sistem tidak melabeli tokoh tertentu, tidak menyimpan koleksi foto/suara pengguna secara permanen (`tempfile.TemporaryDirectory`), dan tidak mencatat `BOT_TOKEN` maupun konten media pengguna ke log HTTP.
3. **Larangan *Namimah* dan Fitnah:** Setiap keluaran laporan menutup analisis dengan pengingat eksplisit agar pengguna tidak meneruskan media sebelum terverifikasi kebenarannya.

### B. Tinjauan Teknologi
- **Deteksi Gambar (*Vision Transformer / ViT*):** Model `prithivMLmods/deepfake-detector-model-v1` membagi gambar ke dalam *patch* untuk mengenali artefak tekstur sintetis dibandingkan foto alami.
- **Deteksi Audio (*Wav2Vec 2.0 XLSR*):** Model `Gustking/wav2vec2-large-xlsr-deepfake-audio-classification` mengekstrak representasi spektral/gelombang suara lintas bahasa untuk membedakan suara manusia alami (*bonafide*) dari suara sintesis (*spoof*).
- **Forensik Digital Ringan:** Pemeriksaan EXIF (tag `Software`, `DateTime`, `Make`, `Model`) membantu mendeteksi apakah gambar berasal dari kamera atau hasil penyuntingan/kompresi ulang; *hash* `SHA-256` menjamin integritas identitas berkas secara deterministik.
- **OCR dan *News Crawling*:** `RapidOCR` (berbasis ONNX Runtime) mengekstrak teks pada tangkapan layar secara lokal di CPU tanpa mengirim gambar ke API OCR eksternal, dilanjutkan *crawling* RSS Bing News (yang mengurai URL penerbit asli) dan Google News Indonesia.

---

## III. Arsitektur dan Metodologi Sistem

### A. Arsitektur Umum
TabayyunBot memisahkan antarmuka interaksi pengguna (`bot.py` untuk Telegram dan `web_app.py` untuk Browser) dari modul inti analisis (`detector.py`, `forensic.py`, `news_crawler.py`, `report.py`):

```mermaid
flowchart LR
  U[Pengguna] --> T[Telegram Bot: bot.py]
  U --> W[Website FastAPI: web_app.py]
  T --> D[detector.py: ViT / Wav2Vec2]
  T --> F[forensic.py: EXIF, SHA-256, RapidOCR]
  T --> N[news_crawler.py: Bing & Google News RSS]
  W --> D
  W --> F
  W --> N
  D --> R[report.py: Indikasi + Catatan Tabayyun]
  F --> R
  N --> R
  R --> U
```

### B. Alur Pemrosesan Dua Tahap (Konteks -> Jawaban -> Crawling)
1. **Tahap 1 — Identifikasi Media & Konteks:** Saat pengguna mengirim media (dengan atau tanpa *caption*), sistem menyimpannya ke direktori temporer terisolasi, menghitung `SHA-256`, mengekstrak metadata, menjalankan model AI, dan membaca teks gambar (OCR) apabila berupa gambar. File temporer otomatis dihapus begitu analisis selesai.
2. **Tahap 2 — Crawling Berita Otomatis & Tanya Jawab:** Jika terdapat *caption* atau teks OCR yang bersih, sistem langsung menyusun variasi kata kunci dari spesifik ke luas (`build_query_candidates`) dan melakukan *crawling* berita. Apabila pengguna menanyakan konteks secara terpisah lewat chat/web, sistem menjawab terlebih dahulu (mengaitkan pertanyaan dengan hasil identifikasi media terakhir pada sesi tersebut), baru menampilkan daftar berita yang sesuai.

### C. Penyaringan Noise OCR dan Deteksi Screenshot
Pada pengujian awal terhadap tangkapan layar media sosial (Instagram Story), teks mentah OCR kerap diawali jam ponsel (`18:20`), persentase baterai, label antarmuka (`CeritaAnda`, `Disukaioleh...`), serta *username* akun. Modul `forensic.py` menerapkan:
- Penyaringan koordinat vertikal (`12%` teratas pada gambar memanjang vertikal) dan skor kepercayaan OCR (`confidence < 0.60`).
- Penghapusan pola UI media sosial dan handle akun (kecuali akun informasi publik berawalan `info_<daerah>`, yang diekstrak nama daerahnya sebagai petunjuk lokasi).
- Pemecahan kata majemuk bahasa Indonesia yang menempel akibat kompresi spasi OCR (misalnya `ditutupsementara` menjadi `ditutup sementara`).
- Deteksi heuristik *screenshot* (tanpa EXIF kamera + rasio tinggi $\ge 1{,}6\times$ lebar atau mengandung teks OCR padat) agar laporan menampilkan catatan khusus bahwa *screenshot* UI sering memicu skor `Fake` tinggi pada model deteksi kamera.

---

## IV. Implementasi

Proyek diorganisasikan pada struktur direktori `tabayyun-bot/`:

| Berkas / Folder | Peran Teknis |
|---|---|
| `config.py` | Memuat `.env`, mengatur `HF_HOME` lokal, batas 20 MB, dan ID model |
| `detector.py` | *Lazy loading* pipeline HuggingFace (`@lru_cache`), pembacaan audio `soundfile` + fallback `imageio-ffmpeg`, normalisasi label `real`/`fake` |
| `forensic.py` | Streaming `SHA-256`, metadata Pillow EXIF / `ffprobe` / `soundfile`, `RapidOCR` + `clean_ocr_lines`, serta `identify_image_context` |
| `news_crawler.py` | Pembentuk kueri bertahap (`build_query_candidates`), parser RSS Bing News (penguraian URL penerbit langsung) & Google News Indonesia |
| `report.py` | Penyusun laporan terstruktur (`format_report`, `format_context_answer`) dengan proteksi batas 4.096 karakter Telegram |
| `bot.py` | Handler Telegram (`/start`, `/help`, `/tentang`, media, dan teks interaktif) dengan pembatasan log `httpx` |
| `web_app.py` & `static/` | Server `FastAPI` (`GET /`, `GET /api/health`, `POST /api/analyze`, `POST /api/crawl`) dan antarmuka web modern aksesibel |
| `evaluate.py` & `cli.py` | Skrip evaluasi metrik dataset dan alat uji baris perintah lokal |
| `Dockerfile` & `docs/` | Konfigurasi container untuk deploy gratis (Hugging Face Spaces, port `7860`) serta dokumentasi |

---

## V. Pengujian dan Evaluasi

### A. Pengujian Unit dan Integrasi (`pytest`)
Pengujian otomatis pada direktori `tests/` memverifikasi seluruh komponen non-bobot-model (dengan *mock* pada inferensi HuggingFace dan API Telegram agar eksekusi cepat dan deterministik):
- `tests/test_forensic.py`: Verifikasi deteksi jenis media, akurasi `SHA-256`, ekstraksi EXIF gambar, metadata WAV, pembersihan noise OCR + pemecahan kata menempel, serta pembentukan konteks gambar.
- `tests/test_detector.py`: Verifikasi normalisasi label dan pengurutan skor keluaran model.
- `tests/test_news_crawler.py`: Verifikasi penyaringan kata tanya bahasa Indonesia, pembangkitan kandidat kueri bertahap, parser Bing News RSS (URL langsung), dan parser Google News RSS.
- `tests/test_report.py`: Verifikasi keberadaan pengingat *tabayyun*, catatan visual *screenshot*, dan pemotongan aman di bawah 4.096 karakter.
- `tests/test_bot.py` & `tests/test_web_app.py`: Verifikasi penolakan file `> 20 MB`, penghapusan otomatis file sementara setelah analisis, alur dua tahap (jawab konteks lalu *crawling*), serta endpoint `FastAPI` (`/api/health`, `/api/analyze`, `/api/crawl`).

### B. Studi Kasus Uji Nyata: Screenshot Instagram Informasi Jalan
Pada pengujian nyata menggunakan tangkapan layar Instagram Story beresolusi `562x1280` tentang penutupan jalan di depan Istana Jatinangor/Cileunyi:
- **Hasil Indikasi AI:** Model gambar mengeluarkan `Fake: 77.0%`, `Real: 23.0%` karena gambar berupa *screenshot* antarmuka Instagram tanpa EXIF kamera (bukan foto kamera langsung). Penambahan `SCREENSHOT_AI_NOTE` berhasil menjelaskan konteks teknis ini kepada pengguna.
- **Perbaikan OCR & Crawling:** Sebelum penyaringan noise, kata kunci pencarian tertahan pada teks status bar (`18 20 10 CeritaAnda cartenszz_21...`) sehingga pencarian berita gagal. Setelah pembersihan OCR (`clean_ocr_lines`) dan relaksasi kueri (`build_query_candidates`), sistem mengekstrak konteks `"Jalan depan Istana Jatinangor ditutup sementara pengecoran berlangsung beberapa hari (cileunyi)"` dan berhasil mengambil artikel berita relevan di sekitar Cileunyi/Purbaleunyi dari `antaranews.com`, `TemaNews`, dan `ANTARA News Megapolitan`.

### C. Evaluasi Kuantitatif Dataset Tim (`evaluate.py`)
Skrip `evaluate.py` telah disediakan untuk mengukur `Accuracy`, `Precision`, `Recall`, `F1-Score`, *confusion matrix* (`TP`, `FP`, `TN`, `FN`), dan latensi rata-rata pada dataset tim (disarankan minimal 50 sampel asli dan 50 sampel palsu berizin untuk masing-masing gambar dan suara, **tanpa membuat deepfake tokoh nyata**):

```powershell
python evaluate.py --dataset dataset --output evaluation_results/metrics.json
```

| Media | Sampel | Accuracy | Precision | Recall | F1 | Latensi Rata-rata |
|---|---:|---:|---:|---:|---:|---:|
| Gambar | `[diisi tim]` | `[diisi tim]` | `[diisi tim]` | `[diisi tim]` | `[diisi tim]` | `[diisi tim]` |
| Suara | `[diisi tim]` | `[diisi tim]` | `[diisi tim]` | `[diisi tim]` | `[diisi tim]` | `[diisi tim]` |

---

## VI. Keterbatasan Sistem

1. **Bias Model terhadap *Screenshot* dan Kompresi:** Model deteksi gambar dilatih pada dataset foto/wajah tertentu, sehingga tangkapan layar media sosial, poster teks, atau gambar terkompresi berat dapat memicu *false positive* (`Fake` tinggi).
2. **Keterbatasan Deteksi Manipulasi Konteks:** Gambar asli yang diberi narasi hoaks (*misattributed media*) tetap terdeteksi `Real` oleh model AI; oleh karena itu fitur *crawling* berita menjadi penyeimbang utama.
3. **Ketiadaan Metadata pada Media Terkompresi:** Pengiriman foto non-dokumen di Telegram maupun unggahan dari media sosial umumnya sudah menghapus EXIF asli; ketiadaan EXIF bukan bukti bahwa media telah dimanipulasi.
4. **Ketergantungan Layanan Eksternal:** *Crawling* berita bergantung pada ketersediaan umpan RSS publik Bing News dan Google News.

---

## VII. Kesimpulan

**TabayyunBot** berhasil mengimplementasikan sistem verifikasi awal media berbasis kecerdasan buatan, forensik digital, OCR kontekstual, dan *crawling* berita otomatis dalam dua antarmuka sekaligus (Telegram Bot dan Web FastAPI). Penerapan prinsip *zero-retention*, penyaringan noise antarmuka media sosial pada OCR, relaksasi kueri berita bertahap, serta penyampaian hasil sebagai indikasi awal (bukan vonis) selaras dengan nilai *tabayyun* (QS. Al-Hujurat: 6) dan *Hifz al-Irdh*. Pengembangan lanjutan disarankan mencakup penambahan model klasifikasi khusus *screenshot* vs kamera serta perluasan evaluasi kuantitatif pada korpus media berbahasa Indonesia.

---

## Daftar Pustaka

1. Al-Qur'an al-Karim, Surah Al-Hujurat ayat 6 (perintah *tabayyun*).
2. Dosovitskiy, A., et al., "An Image is Worth 16x16 Words: Transformers for Image Recognition at Scale," *ICLR*, 2021.
3. Baevski, A., Zhou, Y., Mohamed, A., & Auli, M., "wav2vec 2.0: A Framework for Self-Supervised Learning of Speech Representations," *NeurIPS*, 2020.
4. prithivMLmods, *Deepfake Detector Model v1* (Hugging Face Model Hub: `prithivMLmods/deepfake-detector-model-v1`).
5. Gustking, *Wav2Vec2 Large XLSR Deepfake Audio Classification* (Hugging Face Model Hub: `Gustking/wav2vec2-large-xlsr-deepfake-audio-classification`).
6. RapidAI, *RapidOCR ONNX Runtime Documentation*, https://github.com/RapidAI/RapidOCR.
7. Ramírez, S., *FastAPI Framework Documentation*, https://fastapi.tiangolo.com/.

---

## Pernyataan Penggunaan AI

Perancangan awal, struktur kode, penyusunan antarmuka web FastAPI, modul OCR/*news crawler*, pengujian otomatis, serta draf laporan ilmiah ini disusun dengan bantuan asisten AI. Seluruh anggota tim telah memeriksa, menguji langsung fungsionalitas sistem, memverifikasi dalil syariah ke sumber primer, dan bertanggung jawab penuh atas isi kode serta laporan akhir yang dikumpulkan.
