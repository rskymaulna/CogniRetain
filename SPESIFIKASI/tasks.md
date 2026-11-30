# Tasks — CogniRetain
**Sistem Pembelajaran Berbasis NLP dengan Prinsip *Make It Stick***
Studi Kasus: Mata Kuliah Perancangan Basis Data — Politeknik Negeri Fakfak

> Disusun berdasarkan `design.md` (arsitektur, ERD, algoritma, UI/UX) dan `requirements.md` (FR/NFR).
> Mengikuti metodologi **Rapid Application Development (RAD)**: 4 fase utama — Requirements Planning → User Design (Prototipe) → Rapid Construction → Cutover (Pengujian & Deployment).

---

## Increment 0 — Project Setup & Foundation

- [x] 0.1 Inisialisasi proyek FastAPI (Python 3.12) + struktur folder modular *(NFR-08)*
- [x] 0.2 Setup PostgreSQL async (`asyncpg`) dengan *fallback* SQLite Async (`aiosqlite`) *(NFR-02)*
- [x] 0.3 Setup Uvicorn ASGI server & konfigurasi environment (.env)
- [x] 0.4 Setup enkripsi password (`bcrypt` murni tanpa batasan passlib) *(NFR-07)*
- [x] 0.5 Setup layout dasar MPA dengan pola Dashboard-Sidebar (sidebar kiri, topbar, area konten), termasuk versi mobile (off-canvas menu) *(NFR-10, design.md §9.1)*
- [x] 0.6 Setup dokumentasi otomatis FastAPI (OpenAPI/Swagger)

---

## Increment 1 — Fungsionalitas Inti (Modul Admin & Manajemen Master Data)

### 1.1 Modul Autentikasi
- [x] Rancang & implementasi tabel `Users` (role: admin/dosen/mahasiswa) *(design.md §6.2)*
- [x] Halaman login (username & password) untuk ketiga peran *(FR-01)*
- [x] Validasi kredensial terhadap database sebelum akses diberikan *(FR-02)*
- [x] Redirect ke dashboard sesuai role setelah login berhasil *(FR-03)*
- [x] Activity flow: input → validasi → dashboard/tolak *(design.md §5.1)*

### 1.2 Manajemen Akun (Admin)
- [x] CRUD akun Dosen: tambah, ubah, nonaktifkan *(FR-04)*
- [x] CRUD akun Mahasiswa: tambah, ubah, nonaktifkan *(FR-05)*
- [x] Halaman "Kelola Akun (Dosen/Mahasiswa)" — desktop *(design.md §9.2)*

### 1.3 Manajemen Master Data (Admin)
- [x] Rancang & implementasi tabel `Classes` *(design.md §6.2)*
- [x] Rancang & implementasi tabel `Courses` *(design.md §6.2)*
- [x] CRUD data Kelas: buat, ubah, hapus *(FR-06)*
- [x] CRUD data Mata Kuliah: buat, ubah, hapus *(FR-07)*
- [x] Halaman "Kelola Kelas & Mata Kuliah" — desktop *(design.md §9.2)*

### 1.4 Modul Penugasan (Course Assignment)
- [x] Rancang & implementasi tabel `Course_Assignments` dengan constraint unik `(course_id, lecturer_id, class_id)` *(design.md §6.2)*
- [x] Fitur enroll Mahasiswa ke Kelas (1 Kelas : banyak Mahasiswa) *(FR-08)*
- [x] Fitur menautkan Dosen dengan Mata Kuliah *(FR-09)*
- [x] Fitur menugaskan (Dosen + Mata Kuliah) ke Kelas *(FR-10)*
- [x] Dukung satu Dosen memiliki banyak penugasan (multi kelas/multi mata kuliah) *(FR-11)*
- [x] Halaman daftar seluruh penugasan Dosen–Mata Kuliah–Kelas aktif *(FR-12)*
- [x] Halaman "Penugasan Dosen–Mata Kuliah–Kelas" — desktop *(design.md §9.2)*
- [x] Activity flow lengkap: kelola data → enroll → tautkan Dosen → tugaskan ke Kelas → simpan relasi *(design.md §5.2)*

### 1.5 Dashboard Admin
- [x] Endpoint & halaman ringkasan jumlah Dosen, Mahasiswa, Kelas, Mata Kuliah, status penugasan *(FR-50)*
- [x] Halaman "Dashboard Admin" — desktop *(design.md §9.2)*

### 1.6 Dashboard Dosen & Mahasiswa (kerangka dasar)
- [x] Dosen: halaman "Daftar Penugasan (Mata Kuliah × Kelas)" milik dosen yang login — desktop & mobile *(design.md §9.2, terkait FR-13)*
- [x] Mahasiswa: kerangka "Dashboard Mahasiswa/User" — mobile *(design.md §9.2)*
- [x] Batasi akses Dosen hanya pada Mata Kuliah yang ditugaskan Admin *(FR-13)*
- [x] Batasi akses Mahasiswa hanya pada Mata Kuliah yang ditugaskan ke Kelasnya *(FR-32)*

### 1.7 Pengujian Increment 1
- [x] Black Box Testing (Boundary Value Analysis + Equivalence Partitioning) untuk seluruh fitur Admin *(requirements.md §7.1)*
- [x] Evaluasi umpan balik pengguna sebelum lanjut ke Increment 2 *(design.md §1)*

---

## Increment 2 — Pembentukan Struktur Materi Manual & Generasi Soal Berjenjang (AI Engine)

### 2.1 Manajemen Modul, Bab, & Upload Subbab (Dosen)
- [x] Rancang & implementasi tabel `Modules` (kolom `content_text` agregat, `is_finalized`) *(design.md §6.2)*
- [x] Rancang & implementasi tabel `Chapters` (kolom `order_number`, `title`, `content_text` agregat, `is_finalized`) *(design.md §6.2)*
- [x] Rancang & implementasi tabel `Subchapters` (kolom `order_number`, `title`, `content_path`, `content_text` non-AI) *(design.md §6.2)*
- [x] Fitur Dosen membuat Modul (input judul manual) pada penugasan tertentu *(FR-14)*
- [x] Fitur Dosen membuat Bab (input judul & urutan manual) di dalam Modul *(FR-14B)*
- [x] Fitur Dosen mengunggah file (PDF/Docx) per Subbab di dalam Bab *(FR-14C)*
- [x] Ekstraksi teks non-AI dari file Subbab via `pdfplumber`/`python-docx` *(FR-15)*
- [x] Pembersihan teks ringan (hapus header/footer/nomor halaman/whitespace berlebih — TANPA stopword removal agar teks utuh) *(FR-16)*
- [x] Fitur edit dan atur ulang urutan (reorder) Bab & Subbab *(FR-19)*
- [x] Fitur Finalisasi Bab (agregasi `content_text` Subbab $\rightarrow$ Bab, `is_finalized = true`) *(FR-19B)*
- [x] Fitur Finalisasi Modul (agregasi `content_text` Bab $\rightarrow$ Modul, `is_finalized = true`) *(FR-19C)*
- [x] **Fitur Dosen Menghapus Modul Materi** beserta *Cascade Delete* seluruh produk turunannya *(FR-20C)*

### 2.2 Generasi Soal Berjenjang (AI Engine — Gemini) & Berkas Draf Staging
- [x] Rancang & implementasi tabel `Questions` (segment_level, tipe pg/essay, options JSON, correct_option, answer_key, answer_embedding, is_validated) *(design.md §6.2)*
- [x] Trigger eksplisit dari Dosen untuk Generasi Soal per segmen (setelah Bab/Modul difinalisasi) *(FR-20D)*
- [x] Analisis semantik per level segmen (Subbab, Bab, Modul) untuk identifikasi konsep kunci *(FR-21)*
- [x] Generasi soal via Gemini (`gemini-3.6-flash`) dalam 2 tipe: PG dan Esai singkat *(FR-22)*
- [x] Kuantitas soal per level: Subbab 10 PG/5 Esai, Bab 15 PG/7 Esai, Modul 30 PG/10 Esai *(FR-23)*
- [x] Prompt engineering PG: 1 jawaban benar + distractor relevan semantik *(FR-24)*
- [x] Prompt engineering Esai: pertanyaan retrieval practice + kunci jawaban ideal *(FR-25)*
- [x] **Implementasi Berkas Draf Staging Soal AI JSON** (`storage/staging/questions/module_{id}_draft.json`) *(FR-31B)*
- [x] Integrasi IndoBERT fine-tuned lokal (`./models/indobert-adaptive-lms-v2`) untuk generate & simpan `answer_embedding` dari kunci jawaban esai *(FR-26)*

### 2.3 Validasi Soal (Dosen)
- [x] Halaman tinjau seluruh soal (PG & Esai) per segmen sebelum publikasi *(FR-28)*
- [x] Fitur edit/revisi soal & opsi jawaban PG yang ambigu/tidak relevan/salah *(FR-29)*
- [x] Fitur approve/reject soal per butir dan approve semua *(FR-30)*
- [x] Logika publikasi: komit draf soal dari berkas JSON ke basis data dengan status `is_validated = true` *(FR-31, FR-31B)*

### 2.4 Akses Materi Berjenjang (Mahasiswa)
- [x] Fitur mahasiswa membaca materi sesuai navigasi Bab $\rightarrow$ Subbab *(FR-33, FR-37)*
- [x] **Antarmuka Pembelajaran 3-Kolom Modern** (Top Navbar pencarian & *streak*, Icon Sidebar kiri, Artikel tengah, & Accordion Tree per Bab *collapsed by default*) *(FR-33)*
- [x] Batasi akses kuis hanya untuk soal yang bernilai `is_validated = true` *(FR-31)*

---

## Increment 3 — AI Lanjutan (Spaced Repetition & Short Answer Scoring)

### 3.1 Algoritma Penjadwalan Spaced Repetition (SuperMemo 2 / SM-2)
- [x] Implementasi tabel `Schedules` per segmen (Subbab, Bab, Modul)
- [x] Perhitungan ulang interval, EF, dan `next_review` berdasarkan performa kuis *(FR-47, FR-48)*
- [x] Cek kuis pengulangan yang jatuh tempo (masa kritis lupa) saat mahasiswa login *(FR-34, FR-35)*

### 3.2 Short Answer Scoring (Penilaian Esai Otomatis)
- [x] Vektorisasi jawaban esai mahasiswa menggunakan IndoBERT fine-tuned lokal *(FR-43)*
- [x] Hitung tingkat kemiripan makna menggunakan **Cosine Similarity** *(FR-44)*
- [x] Penentuan status benar/salah (`is_correct`) berdasarkan threshold kemiripan (0.70) *(FR-45)*
- [x] Penilaian Pilihan Ganda otomatis (exact match) *(FR-42)*
- [x] Tampilan kuis mahasiswa dan umpan balik real-time *(FR-38, FR-39, FR-40, FR-46)*
- [x] Fitur Refleksi Mandiri setelah kuis *(FR-41)*

### 3.3 Pengujian Inkremental Selesai
- [x] Unit test & End-to-End flow testing via `pytest tests/test_flow.py` **(6/6 PASSED)**
