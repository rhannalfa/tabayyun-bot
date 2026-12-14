# Panduan Deploy Gratis TabayyunBot Web

Proyek ini menggunakan **PyTorch**, **Transformers**, dan **RapidOCR**, sehingga membutuhkan RAM sekitar **2–4 GB** saat model dimuat. Platform hosting gratis seperti Vercel atau Render Free (512 MB RAM) tidak mencukupi untuk model AI.

Pilihan gratis terbaik (tanpa kartu kredit) yang memberikan **2 vCPU & 16 GB RAM** secara gratis adalah **Hugging Face Spaces (Docker SDK)**.

---

## Langkah Deploy ke Hugging Face Spaces (Gratis, ~5 Menit)

### 1. Buat Akun & Space Baru
1. Daftar atau masuk ke https://huggingface.co
2. Buka https://huggingface.co/new-space
3. Isi detail berikut:
   - **Space name:** `tabayyun-web` (atau nama lain sesuai tim)
   - **License:** `mit`
   - **Select the Space SDK:** pilih **Docker** → **Blank**
   - **Space hardware:** pilih **CPU basic (Free • 2 vCPU • 16 GB)**
   - **Visibility:** **Public** (agar dosen/penguji dapat membuka link tanpa login)
4. Klik **Create Space**.

### 2. Push Source Code ke Space
Salin URL git Space Anda (misalnya `https://huggingface.co/spaces/USERNAME/tabayyun-web`), lalu jalankan di folder `e:\rhan\ICT\tabayyun-bot`:

```powershell
cd e:\rhan\ICT\tabayyun-bot
git remote add hf https://huggingface.co/spaces/USERNAME/tabayyun-web
git push hf main
```
*(Saat diminta password git ke Hugging Face, gunakan **Access Token** dengan izin `write` dari https://huggingface.co/settings/tokens).*

### 3. Tunggu Build Selesai
- Hugging Face Spaces otomatis membaca [Dockerfile](../Dockerfile) dan membangun container (`uvicorn web_app:app --host 0.0.0.0 --port 7860`).
- Setelah status berubah menjadi **Running**, buka tab **App** atau URL publiknya:
  `https://USERNAME-tabayyun-web.hf.space` (atau `https://huggingface.co/spaces/USERNAME/tabayyun-web`).
- Uji mengunggah 1 gambar untuk memicu pengunduhan cache model pertama kali di server Space.

---

## Alternatif Tambahan: Menjalankan Bot Telegram + Web Secara Terpisah
- Website publik di Hugging Face Spaces melayani `web_app.py` (tidak membutuhkan `BOT_TOKEN`).
- Jika Anda juga ingin menjalankan bot Telegram (`bot.py`), tetap bisa dijalankan lokal dengan `.\.venv\Scripts\python.exe bot.py` menggunakan `.env` milik Anda.
