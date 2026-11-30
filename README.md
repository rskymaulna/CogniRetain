# CogniRetain LMS — Make It Stick

**CogniRetain LMS** adalah Learning Management System (LMS) cerdas berbasis **Natural Language Processing (NLP)** dan prinsip sains kognitif *"Make It Stick"* untuk meningkatkan retensi memori jangka panjang mahasiswa melalui *active recall*, *priming*, penilaian esai semantik otomatis, serta penjadwalan pengulangan berkala (*spaced repetition*).

---

## Fitur Utama

### 1. Manajemen Akademik & Multi-Role RBAC
- **Admin**: Pengelolaan data master dosen, mahasiswa (termasuk bulk import CSV/Excel), kelas, mata kuliah, serta relasi perkuliahan.
- **Dosen**: Unggah & kurasi modul materi (PDF/DOCX/TXT) ke dalam hirarki **Modul → Bab → Subbab**, generasi soal otomatis ke staging untuk review/validasi, serta pengelolaan tugas kelas.
- **Mahasiswa**: 3-pane *flush reader* dengan *initial priming*, kuis pilihan ganda & esai dengan timer, umpan balik instan, riwayat evaluasi, serta alur **Daily Review** berbasis jadwal jatuh tempo SM-2.

### 2. Mesin Kecerdasan Buatan & NLP
- **Ekstraksi Dokumen Multiformat**: Mengekstrak teks dan gambar dari PDF, DOCX, dan TXT serta membersihkan *frontmatter*, header, dan footer non-materi.
- **Multi-AI Question Generation Cascade 5-Tier**: Menghasilkan soal Pilihan Ganda dan Esai dengan mekanisme *automatic fallback*:
  1. **Gemini** (Tier 1)
  2. **Qwen2.5-7B-Instruct** via Hugging Face Inference API (Tier 2)
  3. **DeepSeek** (Tier 3)
  4. **Groq / xAI Grok** (Tier 4)
  5. **Fallback Lokal** berbasis NLP / template (Tier 5)
- **Penilaian Esai Otomatis (ASAG)**: Menggunakan model embedding lokal **IndoBERT fine-tuned** dengan *cosine similarity* dan fallback otomatis ke model multilingual hub / mode pseudo-embedding jika bobot lokal tidak tersedia.
- **Spaced Repetition Engine — SuperMemo 2 (SM-2)**: Mengonversi skor kuis (`0–100%`) ke skala kualitas ingatan (`0–5`) untuk menghitung *easiness factor* dan interval pengulangan optimal berikutnya.

---

## Tech Stack

| Lapisan | Teknologi |
| :--- | :--- |
| **Backend** | Python 3.11+, FastAPI 2.0, Uvicorn, Gunicorn |
| **Database & ORM** | SQLAlchemy 2.0 Async, PostgreSQL (`asyncpg`) / SQLite (`aiosqlite`) |
| **Frontend** | Jinja2 Templates (MPA), HTML5, CSS3, Vanilla JS |
| **AI & NLP** | PyTorch, Transformers, Sentence-Transformers (IndoBERT), Google Generative AI, Hugging Face API, DeepSeek, Groq |
| **Ekstraksi Dokumen** | PyMuPDF (`fitz`), `pdfplumber`, `pypdf`, `python-docx`, `openpyxl` |
| **Keamanan** | JWT Cookie (`python-jose`), `passlib` + `bcrypt`, Role-Based Access Control (RBAC) |
| **Deployment** | Docker, Docker Compose, Nginx Reverse Proxy, Systemd |

---

## Instalasi & Menjalankan Secara Lokal

### 1. Clone Repository & Buat Virtual Environment
```bash
git clone https://github.com/rskymaulna/CogniRetain.git
cd CogniRetain
python -m venv .venv
```

Aktifkan virtual environment:
- **Windows (PowerShell):**
  ```powershell
  .\.venv\Scripts\Activate.ps1
  ```
- **Linux / macOS:**
  ```bash
  source .venv/bin/activate
  ```

### 2. Instal Dependensi
*(Opsional untuk mesin tanpa GPU NVIDIA, instal PyTorch CPU terlebih dahulu agar lebih ringan):*
```bash
pip install --upgrade pip
pip install torch --index-url https://download.pytorch.org/whl/cpu
pip install -r requirements.txt
```

### 3. Konfigurasi Environment Variables
Salin template konfigurasi `.env.example` menjadi `.env`:
- **Windows (PowerShell):** `Copy-Item .env.example .env`
- **Linux / macOS:** `cp .env.example .env`

Sesuaikan nilai di `.env` sesuai kebutuhan:

| Variabel | Keterangan |
| :--- | :--- |
| `SECRET_KEY` | Secret key acak yang kuat untuk signing JWT |
| `DATABASE_URL` | Koneksi PostgreSQL (`postgresql+asyncpg://...`) atau kosongkan untuk fallback SQLite |
| `APP_TIMEZONE` | Zona waktu aplikasi (default: `Asia/Jakarta`) |
| `EMBEDDING_MODEL_PATH` | Lokasi model embedding IndoBERT lokal |
| `GEMINI_API_KEY` | API key Google AI Studio (Tier 1 generator soal) |
| `HF_API_TOKEN` | Token Hugging Face Inference API untuk Qwen2.5 (Tier 2) |
| `DEEPSEEK_API_KEY` | API key DeepSeek (Tier 3) |
| `GROQ_API_KEY` / `GROK_API_KEY` | API key Groq / xAI Grok (Tier 4) |
| `ENABLE_DOCS` | Set `true` untuk mengaktifkan dokumentasi API interaktif (default `false`) |

> **Catatan Bobot Model:**  
> Berkas bobot model berukuran besar (`*.safetensors`) dikecualikan dari Git. Jika Anda memiliki bobot IndoBERT fine-tuned secara terpisah, letakkan di direktori model sesuai `EMBEDDING_MODEL_PATH`. Jika tidak tersedia di lokal, sistem otomatis melakukan fallback ke model hub multilingual atau mode pseudo-embedding saat startup.

### 4. Jalankan Aplikasi
```bash
python main.py
```
Atau menggunakan Uvicorn:
```bash
uvicorn main:app --host 127.0.0.1 --port 8000 --reload
```
Buka browser dan akses `http://127.0.0.1:8000`.

---

## Akun Default (Auto-Seed)

Saat tabel pengguna masih kosong, sistem otomatis membuat akun sampel berikut beserta data contoh kelas dan modul:

| Role | Username | Password |
| :--- | :--- | :--- |
| **Admin** | `admin` | `admin123` |
| **Dosen** | `dosen` | `dosen123` |
| **Mahasiswa** | `mhs` | `mhs12345` |

> Segera ubah seluruh password default sebelum digunakan di lingkungan produksi.

---

## Verifikasi & Pengujian

Jalankan skrip verifikasi internal untuk memeriksa inisialisasi database, algoritma SM-2, penilaian esai IndoBERT, pembersihan teks, dan konversi zona waktu:

```bash
python test_app.py
```

---

## Deployment Produksi

- **Docker Compose**: Pastikan konfigurasi `.env` dan model sudah siap, lalu jalankan `docker compose up -d --build` untuk menjalankan layanan PostgreSQL dan FastAPI.
- **Ubuntu VPS (Bare-Metal)**: Tersedia skrip otomasi instalasi awal, pembaruan aplikasi, serta konfigurasi Nginx reverse proxy dan Systemd service.
