# Design Document

## CogniRetain — Sistem Pembelajaran Berbasis Natural Language Processing (NLP) dengan Prinsip *Make It Stick*
**Studi Kasus:** Mata Kuliah Perancangan Basis Data — Politeknik Negeri Fakfak

---

## 1. Metodologi Pengembangan

Sistem dikembangkan menggunakan **metode Rapid Application Development (RAD)** (pendekatan James Martin / Kendall & Kendall), yang menekankan siklus pengembangan cepat dan keterlibatan pengguna akhir (Dosen & Mahasiswa) secara intensif melalui perancangan prototipe interaktif. Metode ini terdiri dari 4 fase utama:

1. **Requirements Planning (Perencanaan Syarat/Kebutuhan)** — identifikasi kebutuhan fungsional, penetapan arsitektur, penyelarasan kurikulum Make It Stick dengan dosen ahli, wawancara, dan kuesioner.
2. **User Design (Perancangan Pengguna & Desain Prototipe)** — perancangan cetak biru teknis dan prototipe interaktif (desain sistem, flowchart, use case, activity diagram, struktur database 15 tabel, UI/UX 3-pane flush reader, priming modal, dan staging area soal) yang ditinjau dan divalidasi langsung oleh Dosen dan Mahasiswa.
3. **Construction (Konstruksi Cepat)** — implementasi kode fungsional secara terintegrasi dan cepat menggunakan FastAPI, SQLAlchemy Async, parser dokumen non-AI, mesin Multi-AI Cascade (Gemini, Qwen, DeepSeek, Groq, KeyBERT), model transformer lokal IndoBERT untuk penilaian esai, dan algoritma Spaced Repetition SuperMemo 2 (SM-2), disertai pengujian komponen simultan (*continuous testing*).
4. **Cutover (Peralihan Sistem & Pengujian Akhir)** — pengujian akhir komprehensif (Black Box Testing, uji korelasi penilaian esai SRCC, dan uji kegunaan SUS), deployment ke Cloud VPS Ubuntu dengan Nginx, pelatihan pengguna, serta pengalihan ke penggunaan operasional perkuliahan aktif.

> **Catatan revisi desain:** Rancangan awal mengandalkan segmentasi otomatis (AI mendeteksi batas Bab/Subbab dari satu dokumen utuh berukuran besar). Pendekatan ini dievaluasi ulang karena berpotensi menimbulkan beban komputasi/biaya API yang signifikan untuk materi berukuran ratusan halaman (banyak pemanggilan model generatif per upload). Rancangan final menggantinya dengan **pembentukan struktur secara manual oleh Dosen** (Dosen membuat judul Modul → membuat Bab → mengunggah file per Subbab di dalam Bab tersebut), sementara sistem hanya melakukan ekstraksi teks murni (non-AI) dari tiap file yang diunggah. Untuk generasi soal PG/Esai, sistem menggunakan arsitektur Multi-AI Cascade (Gemini, Qwen, DeepSeek, Groq) dengan fallback lokal berbasis **KeyBERT & SentenceTransformer**.

---

## 2. Arsitektur Sistem

### 2.1 Gambaran Umum
Sistem memisahkan tiga peran utama yang saling berkesinambungan:
- **Admin** → pengelola master data & tata kelola relasi, dengan akses **CRUD penuh** (Create, Read, Update, Delete) atas akun Dosen/Mahasiswa, Kelas, Mata Kuliah, keanggotaan Mahasiswa–Kelas, serta tautan dan penugasan Dosen–Mata Kuliah–Kelas (Perkuliahan) — bukan sekadar operasi tambah data. Peran ini menjadi prasyarat sebelum Dosen maupun Mahasiswa dapat menggunakan fitur inti sistem.
- **Dosen** → kurator materi & pengendali struktur, terbatas pada Mata Kuliah yang telah ditugaskan Admin kepadanya. Dosen **membentuk struktur materi secara manual**: membuat judul Modul, membuat Bab-Bab di dalamnya, lalu mengunggah file (PDF/Docx) per Subbab di dalam tiap Bab — sistem hanya mengekstrak teks dari file tersebut (tanpa AI) untuk ditampilkan. Setelah struktur suatu Bab/Modul difinalisasi, Dosen dapat memicu **generasi soal PG & Esai berbasis AI (Gemini)** sesuai level segmen (Subbab/Bab/Modul) — semuanya melalui tahap validasi manusia oleh Dosen sebelum dipublikasikan. Satu Dosen dapat memiliki banyak penugasan (ke banyak Kelas dan/atau banyak Mata Kuliah).
- **Mahasiswa** → pelaksana pembelajaran mandiri dengan siklus *Make It Stick* yang **mengikuti struktur segmen materi** (pre-test → baca Subbab → post-test Subbab → ... → tes Bab → ... → tes Modul → refleksi → penjadwalan ulang), terbatas pada Mata Kuliah yang ditugaskan ke Kelas tempatnya terdaftar.

**Alur ketergantungan data (setup awal oleh Admin):**
```
Admin kelola (CRUD): Dosen, Mahasiswa, Kelas, Mata Kuliah
        │
        ▼
Admin menautkan Dosen ↔ Mata Kuliah
        │
        ▼
Admin menugaskan (Dosen + Mata Kuliah) ↔ Kelas
        │
        ▼
Dosen (pada penugasan tsb) buat Modul (judul materi)
        │
        ▼
Dosen buat Bab (judul, urutan) di dalam Modul
        │
        ▼
Dosen tambah materi per Subbab di dalam Bab (opsi: upload file PDF/Docx/TXT ATAU input teks langsung)
        │
        ▼
Sistem simpan content_text Subbab (ekstraksi non-AI dari file / teks langsung)
        │
        ▼
Dosen Finalisasi Bab/Modul → Sistem Generate Soal PG & Esai per Segmen (Gemini) → Dosen Validasi
        │
        ▼
Mahasiswa (anggota Kelas tsb) mengakses Materi & Kuis per Segmen
```

### 2.2 Tech Stack

| Layer | Teknologi |
|---|---|
| Backend Framework | **FastAPI** (Python, arsitektur asinkron) |
| ASGI Server | **Uvicorn** |
| Bahasa Pemrograman | **Python 3.12** |
| Database | **PostgreSQL** (RDBMS utama) dengan *fallback* **SQLite Async** (`cogniretain.db`) |
| Penyimpanan Draf Staging | **JSON Filesystem Storage** (`storage/staging/`) untuk menyimpan draf segmentasi dan soal sebelum persetujuan Dosen ke DB |
| Model AI Generasi Soal (NLG & Keyword) | **Multi-AI Provider Cascade** (Gemini, Qwen, DeepSeek, Groq) + **KeyBERT** & **SentenceTransformer (`paraphrase-multilingual-MiniLM-L12-v2`)** — ekstraksi kata kunci, Cloze deletion (PG), pencarian distractor semantik, & generasi soal Esai |
| Model Penilaian (Short Answer Scoring) | **IndoBERT fine-tuned lokal (`./models/indobert-adaptive-lms-v2`)** — dipanggil via thread pool asinkron (`asyncio.to_thread`) dengan CPU multithreading (`torch.set_num_threads`), JIT Warmup pada startup, & fallback fast TF-IDF |
| Metrik Kemiripan | **Cosine Similarity** — antara embedding jawaban esai mahasiswa vs kunci jawaban |
| Algoritma Penjadwalan | **SuperMemo 2 (SM-2)** |
| Alat Pengembangan | VS Code, Anaconda 26.1.1, Windows 11 |

### 2.3 Alasan Pemilihan Teknologi
- **FastAPI**: mendukung pemrosesan asinkron sehingga proses AI (generasi puluhan soal per segmen materi via Gemini) tidak memblokir request lain, disertai dokumentasi otomatis, type checking, dan dependency injection bawaan.
- **PostgreSQL**: mendukung tipe data ekstensif (array, JSON/JSONB) yang relevan untuk menyimpan opsi jawaban PG dan vektor embedding esai, serta performa baca/tulis stabil untuk beban kerja OLTP dengan struktur data hierarkis (Modul → Bab → Subbab → Soal).

---

## 3. Alur Sistem (Flowchart)

### 3.1 Alur Sisi Admin (Setup Master Data & Kelola User — Operasi CRUD)
```
Login Admin
   │
   ▼
Manajemen User ──► [Tab Dosen] ──► CRUD Dosen + Klik "View" ──► Halaman Profil Dosen (NIDN, Matkul Diampu)
   │               [Tab Mahasiswa] ──► CRUD Mahasiswa + Klik "View" ──► Halaman Profil Mahasiswa (Grafik Retensi + Tabel Riwayat Belajar)
   ▼
Manajemen Kelas (Card bersusun rapat menyerupai baris tabel)
   │
   ▼ Klik Card Kelas
Halaman Detail Kelas (Daftar Mahasiswa + Tombol Edit/Delete Kelas + Tambah Mahasiswa + Create Mahasiswa / Import CSV/Excel)
   │  └─ Import CSV/Excel: Kolom (Nama, NIM, Kelas, Thn Masuk, Smstr) → Auto-generate Username=NIM, Password=NIM
   ▼
Manajemen Mata Kuliah
   │
   ▼ Klik Detail Mata Kuliah
Tautkan Dosen ↔ Mata Kuliah ↔ Kelas (Perkuliahan) + CRUD Mata Kuliah
   │
   ▼
Simpan/Perbarui/Hapus Data pada Database
```

> Seluruh langkah di atas bersifat CRUD penuh dengan pemisahan tab pada Manajemen User, tampilan card rapat pada Manajemen Kelas, fitur unggah berkas bulk CSV/Excel untuk registrasi mahasiswa otomatis, dan halaman detail profil per pengguna.

### 3.2 Alur Sisi Dosen (Pembentukan Struktur Manual, Upload, dan Generasi Soal)
```
Login Dosen
   │
   ▼
Pilih Sidebar "Kelas" ──► Dropdown per Mata Kuliah (- Matkul 1 ... - Matkul n)
   │
   ▼ Klik Card Kelas (bersusun rapat)
Halaman Detail Kelas Dosen
   ├─ Tab Kelas  : Daftar Mahasiswa ──► Klik Mahasiswa ──► Detail Profil Mahasiswa (History & Retensi Matkul tsb)
   └─ Tab Modul  : CRUD Modul (Judul) ──► Buat Bab (Judul, Urutan) ──► Upload File/Teks Subbab (Ekstraksi Non-AI)
   │
   ▼
Finalisasi Bab & Modul ──► Trigger Generate Soal AI per Segmen (Subbab: 10/5, Bab: 15/7, Modul: 30/10)
   │
   ▼
Dosen Meninjau & Validasi Draf Soal (`is_validated = true`)
```

### 3.3 Alur Sisi Mahasiswa (Belajar, Priming Metakognitif, Syarat Kelulusan 70%, & Daily Review)
```
Login Mahasiswa / Akses Application
   │
   ▼
Cek Status Kuis Pengulangan (Daily Review)
   │
   ├─ Daily Review Jatuh Tempo (Due)? ──► Ya → BLOCKING MODAL DAILY REVIEW (Mahasiswa WAJIB selesaikan test, tidak bisa di-close/pindah menu)
   │                                           │
   ▼ Tidak / Setelah Selesai                   │
   ◄───────────────────────────────────────────┘
   │
   ▼
Sidebar "Kelas" ──► [Tab Kelas : Read-only Daftar Mahasiswa] | [Tab Mata Kuliah : Riwayat Belajar & Tombol "Belajar"]
   │
   ▼ Klik Tombol "Belajar"
MODAL PROMPT PEMIKIRAN SEBELUM BELAJAR (Longtext Priming Input — Wajib Diisi & Submit)
   │
   ▼
Membaca Subbab (Layout Flush 3-Pane Reader & Topbar Minimalis 60px)
   │
   ▼
Post-test Subbab (Immediate Recall) — 10 PG + 5 Esai (dinilai NLP)
   │
   ▼
Sistem: Hitung Skor % Akhir & Catat `TestAttempt` (snapshot JSON detail per nomor)
   │
   ├─ Skor < 70.0% (TIDAK LULUS)? ──► Opsi: Klik "Ulangi Ujian Ini Sekarang 🔄" (Subbab & Ujian berikutnya TERKUNCI 🔒)
   │
   ▼ Skor ≥ 70.0% (LULUS)
Subbab & Ujian Tahap Berikutnya TERBUKA (Unlocked)
   │
   ▼
[Masih ada Subbab lain?] ── Ya → Ulangi Siklus Subbab
   │ Tidak
   ▼
Tes Tingkat Bab (15 PG + 7 Esai) ──► Lulus ≥ 70%? ──► Tes Modul (30 PG + 10 Esai) ──► Refleksi Mandiri
   │
   ▼
Rekalkulasi SM-2 → Update Dashboard & Menu Daily Review (Tab Kuis Saat Ini & Tab Riwayat 10 entry)
```

### 3.4 Alur Modul Tugas (Penugasan Segmen Materi Standalone oleh Dosen)
```
Dosen Sidebar "Tugas" ──► Dropdown per Mata Kuliah (- Matkul 1 ... - Matkul n)
   │
   ├─ Tab Tugas Aktif     : Card Tugas Rapat ──► Klik Card ──► Daftar Mahasiswa (Status Selesai, Nilai, Detail Pengerjaan)
   └─ Tab Tugas Selesai   : Riwayat Tugas
   │
   ▼ Tombol "Buat Tugas Baru"
Dosen Penugaskan Segmen Materi Standalone (Subbab, Bab, atau Modul) + Tenggat Waktu (Dapat Diperpanjang)
   │
   ▼
Mahasiswa Sidebar "Tugas"
   ├─ Tab Tugas Saat Ini  : Card Tugas Aktif ──► Klik ──► Langsung Masuk ke Materi/Tes yang Ditugaskan (Lulus ≥ 70%)
   └─ Tab Riwayat Tugas   : Card Riwayat ──► Klik ──► Detail Pengerjaan & Nilai Akhir
```

---

## 4. Use Case Diagram (Deskripsi)

**Aktor:** Admin, Dosen, Mahasiswa

| Aktor | Use Case |
|---|---|
| Admin | CRUD Akun Dosen, CRUD Akun Mahasiswa, CRUD Data Kelas, CRUD Data Mata Kuliah, CRUD Keanggotaan Mahasiswa–Kelas, CRUD Tautan Dosen–Mata Kuliah, CRUD Penugasan (Perkuliahan) Mata Kuliah–Dosen ke Kelas |
| Dosen | Lihat Dashboard (Retensi & Info), Lihat Daftar Kelas (card, filter per Mata Kuliah), Lihat Detail Kelas (tabel mahasiswa + info Mata Kuliah/Materi), Lihat Daftar Mata Kuliah, Lihat Detail Mata Kuliah, Buat Modul, Buat Bab, Upload File per Subbab, Edit/Reorder Bab-Subbab, Finalisasi Bab/Modul, Generate Soal PG & Esai per Segmen, Validasi/Edit/Hapus/Tambah Manual/Reject Soal, Publish Soal & Materi, CRUD Tugas, Nilai & Feedback Pengumpulan Tugas, Lihat Progres & Statistik Retensi Mahasiswa |
| Mahasiswa | Akses & Baca Materi per Bab/Subbab, Retrieval Practice per Subbab/Bab/Modul (Kerjakan Kuis PG & Esai), Lihat Hasil Kuis (feedback instan), Kerjakan Kuis Spaced Repetition (wajib sesuai jadwal), Lihat Daftar Tugas & Kumpulkan Tugas, Lihat Nilai & Feedback Tugas |
| Sistem | Ekstraksi Teks Non-AI dari File Subbab, Generate Soal Berjenjang (AI), Generate Jadwal Pengulangan Otomatis (berdasarkan performa kuis per segmen) |

Relasi kunci:
- Admin → *CRUD Akun* (Dosen/Mahasiswa) & *CRUD Kelas/Mata Kuliah* → *CRUD Tautan Dosen–Mata Kuliah* → *CRUD Penugasan ke Kelas* (menghasilkan/memperbarui/menghapus baris `Perkuliahan`).
- Dosen hanya dapat mengakses halaman **Kelas** dan **Matakuliah** (beserta turunannya: *Buat Modul/Bab/Subbab*, *Validasi Soal*, *CRUD Tugas*) untuk `Perkuliahan` miliknya (relasi *include*/prasyarat terhadap use case Admin di atas). Halaman **Kelas** menampilkan card kelas (dapat difilter per Mata Kuliah bila Dosen mengampu >1 Mata Kuliah) yang *meng-include* navigasi ke Detail Mata Kuliah melalui daftar Materi di dalamnya.
- Upload File per Subbab *meng-include* use case *Ekstraksi Teks Non-AI* (proses ringan, bukan AI) untuk menampilkan `content_text`, dan dapat langsung *meng-include* use case *Generate Soal per Segmen* (AI) pada level Subbab tanpa menunggu finalisasi. Finalisasi Bab/Modul *meng-include* use case *Generate Soal per Segmen* (AI) pada level Bab/Modul, yang dipicu eksplisit oleh Dosen, sebelum use case *Validasi Soal* oleh Dosen dapat dilakukan.
- Mahasiswa hanya dapat *Akses Materi* pada Mata Kuliah yang ditugaskan ke Kelas tempatnya terdaftar, dan alur belajarnya *meng-include* pengerjaan tes pada tiap level segmen (Subbab → Bab → Modul).
- Mahasiswa → *Retrieval Practice* (per segmen) → sistem mencatat performa → *Generate Jadwal* (SM-2) → muncul kembali sebagai *Kuis Spaced Repetition*.
- Modul **Tugas** berjalan independen: Dosen *CRUD Tugas* pada `Perkuliahan` miliknya → Mahasiswa *Kumpulkan Tugas* → Dosen *Nilai & Beri Feedback* (manual, bukan bagian dari alur Soal AI/Spaced Repetition).

---

## 5. Activity Diagram (Deskripsi Alur Detail)

### 5.1 Masuk Aplikasi (Login)
User akses sistem → sistem tampilkan halaman login → user input username & password → sistem simpan & validasi ke database → jika cocok, sistem arahkan ke dashboard sesuai role (Admin/Dosen/Mahasiswa); jika tidak, proses ditolak.

### 5.2 Manajemen Master Data & Penugasan (sisi Admin — CRUD)
Admin akses aplikasi → pilih menu Kelola Data → Admin melakukan operasi **CRUD** (tambah/lihat/ubah/hapus-nonaktifkan) data Dosen dan/atau Mahasiswa → data disimpan/diperbarui/dihapus pada tabel `Users` → Admin melakukan **CRUD** data Kelas dan Mata Kuliah → data disimpan/diperbarui/dihapus pada tabel `Kelas` dan `Mata_Kuliah` → Admin melakukan **CRUD** keanggotaan Mahasiswa pada Kelas (enroll/ubah/unenroll) → baris tersimpan/diperbarui/dihapus pada tabel `Mahasiswa_Kelas` → Admin memilih satu Dosen dan menautkannya ke satu Mata Kuliah (dapat diubah/dilepas kembali) → Admin menugaskan pasangan (Dosen, Mata Kuliah) tersebut ke satu Kelas, atau mengubah/menghapus penugasan yang sudah ada → sistem menyimpan/memperbarui/menghapus relasi pada tabel `Perkuliahan` → proses selesai; Dosen terkait kini dapat melihat penugasan tersebut pada halaman Kelas & Matakuliah miliknya, dan Mahasiswa pada kelas tersebut dapat mengakses materi setelah Dosen mempublikasikannya.

### 5.3 Pembentukan Struktur Materi (Manual) dan Generasi Soal Berjenjang (sisi Dosen)
Dosen akses aplikasi → sistem tampilkan daftar Penugasan (Mata Kuliah × Kelas) milik Dosen → Dosen memilih satu Penugasan → Dosen membuat Modul (input judul materi) → Dosen membuat Bab (input judul & urutan) di dalam Modul → Dosen mengunggah file (PDF/Docx) per Subbab di dalam Bab tersebut → sistem melakukan **Ekstraksi Teks Non-AI** (python-docx/pdfplumber) beserta pembersihan ringan (tanpa stopword removal) → teks langsung disimpan sebagai `content_text` pada `Subchapters` dan ditampilkan ke Dosen tanpa perlu tahap tinjau/koreksi struktur (karena struktur sudah ditentukan manual oleh Dosen sejak awal) → setelah seluruh Subbab dalam satu Bab diunggah, Dosen **memfinalisasi Bab** (sistem meng-agregasi `content_text` seluruh Subbab menjadi `content_text` Bab) → setelah seluruh Bab dalam Modul selesai, Dosen **memfinalisasi Modul** (agregasi serupa di level Modul) → Dosen memicu **Generate Soal PG & Esai** (Gemini) untuk tiap Subbab (10 PG + 5 Esai), tiap Bab (15 PG + 7 Esai), dan/atau keseluruhan Modul (30 PG + 10 Esai) → sistem menyimpan draf soal ke staging JSON → Dosen melakukan validasi (edit/approve) atas soal-soal tersebut → data disimpan ke database (soal tertaut ke `Perkuliahan`, `Chapters`/`Subchapters` terkait, `is_validated = true`) → proses selesai, siap distribusi ke mahasiswa pada Kelas yang ditugaskan.

### 5.4 Sesi Belajar & Penjadwalan Berjenjang (sisi Mahasiswa)
Mahasiswa akses aplikasi → sistem tampilkan daftar kuis sesuai jadwal pengulangan (per segmen) → mahasiswa jawab kuis perulangan (jika ada) → sistem lakukan Penilaian (PG: exact match; Esai: NLP/Cosine Similarity) → mahasiswa lanjut ke materi baru: pilih Bab → pilih Subbab pertama yang belum selesai → Pre-test → Baca Subbab → Post-test Subbab (10 PG + 5 Esai, dinilai otomatis) → jika masih ada Subbab lain dalam Bab tersebut, ulangi siklus Subbab; jika seluruh Subbab dalam Bab telah selesai, sistem sajikan Tes Tingkat Bab (15 PG + 7 Esai) → jika masih ada Bab lain, ulangi siklus Bab; jika seluruh Bab dalam Modul telah selesai, sistem sajikan Tes Tingkat Modul (30 PG + 10 Esai) → Mahasiswa mengisi Refleksi Mandiri → Sistem menghitung **Set Jadwal Pengulangan Baru** (SM-2) untuk tiap segmen yang baru dikerjakan → data disimpan ke database → proses berakhir, dashboard progres belajar mahasiswa diperbarui.

### 5.5 Modul Tugas & Pengumpulan Tugas (sisi Dosen & Mahasiswa)
Dosen akses halaman Matakuliah/Kelas pada `Perkuliahan` miliknya → membuat Tugas (judul, deskripsi, deadline) → data disimpan ke tabel `Tugas` → Mahasiswa pada Kelas terkait melihat daftar Tugas → mengunggah berkas jawaban sebelum deadline → data disimpan ke tabel `Pengumpulan_Tugas` → Dosen meninjau seluruh Pengumpulan Tugas pada suatu Tugas → memberi nilai & feedback manual → data diperbarui pada `Pengumpulan_Tugas` → Mahasiswa melihat nilai & feedback tersebut pada dashboard/halaman Tugas miliknya. Proses ini berjalan terpisah dari alur Materi (5.3) dan penilaian otomatis AI.

---

## 6. Desain Basis Data

### 6.1 ERD (ringkasan relasi)
```
Users [role=mahasiswa] (1) ──< Mahasiswa_Kelas >── (1) Kelas     (mahasiswa dapat tercatat per tahun ajaran)
Users [role=dosen] (1) ──< Perkuliahan >── (1) Mata_Kuliah
Kelas (1) ──< Perkuliahan                          (satu kelas bisa punya banyak penugasan mata kuliah)

Perkuliahan (1) ──< Modules (uploaded by Dosen, pada penugasan tsb)
Modules (1) ──< Chapters (Bab)
Chapters (1) ──< Subchapters (Subbab)

Questions ──> tertaut ke SATU dari: Modules (level Modul) / Chapters (level Bab) / Subchapters (level Subbab)
Users [Mahasiswa] (1) ──< Quiz_Attempts >── (1) Questions
Users [Mahasiswa] (1) ──< Schedules >── (1) Questions
Users [Mahasiswa] (1) ──< Reflections >── (1) Modules / Chapters / Subchapters

Perkuliahan (1) ──< Tugas                                   (fitur penugasan terpisah dari materi & soal AI)
Tugas (1) ──< Pengumpulan_Tugas >── (1) Users [Mahasiswa]
```

> Catatan relasi: satu **Dosen** dapat memiliki banyak baris `Perkuliahan` (banyak Kelas dan/atau banyak Mata Kuliah). Satu **Kelas** dapat memiliki banyak `Perkuliahan`. Keanggotaan mahasiswa pada kelas dicatat melalui tabel penghubung `Mahasiswa_Kelas` (bukan kolom langsung di `Users`) agar riwayat kelas per tahun ajaran tetap dapat dilacak. Satu **Modul** memiliki banyak **Bab**, satu **Bab** memiliki banyak **Subbab** — struktur ini dibentuk **secara manual oleh Dosen** (buat Modul → buat Bab → upload file per Subbab), bukan hasil deteksi otomatis; sistem hanya mengekstrak teks murni dari tiap file Subbab yang diunggah. Entitas `Tugas`/`Pengumpulan_Tugas` merupakan modul penugasan konvensional (terpisah dari alur Materi → Soal AI di atas) yang ditambahkan mengikuti struktur LMS umum, dan tidak mengubah alur pembentukan/upload Materi.

### 6.2 Struktur Tabel

**Tabel: `Users`**
Mengelola identitas & otoritas akses (Admin/Dosen/Mahasiswa).
| Kolom | Deskripsi |
|---|---|
| id | ID unik pengguna (NIM untuk mahasiswa, NIDN untuk dosen, ID internal untuk admin) |
| username | Nama pengguna untuk login |
| password | Kata sandi terenkripsi |
| role | `admin`, `dosen` (manager/validator), atau `mahasiswa` (active learner) |
| full_name | Nama lengkap pengguna |
| avatar_url | URL foto profil pengguna |
| tahun_masuk | Tahun masuk mahasiswa (khusus role mahasiswa) |
| semester_aktif | Semester berjalan mahasiswa |
| created_at | Waktu pembuatan akun |

> Catatan: kolom keanggotaan kelas (`kelas_id`) yang sebelumnya melekat langsung pada `Users` dipindahkan ke tabel penghubung `Mahasiswa_Kelas` (lihat di bawah), agar satu mahasiswa dapat memiliki riwayat kelas per tahun ajaran, bukan satu relasi tetap.

**Tabel: `Kelas`**
Menyimpan data kelas yang dibuat Admin, menampung banyak mahasiswa.
| Kolom | Deskripsi |
|---|---|
| id | ID unik kelas |
| name | Nama/kode kelas (mis. "MI-1A", "MI-2A") |
| angkatan | Tahun angkatan kelas (mis. 2024) |
| created_by | FK → Users (admin pembuat) |
| created_at | Waktu pembuatan data kelas |

**Tabel: `Mahasiswa_Kelas`**
Tabel penghubung (many-to-many) antara Mahasiswa dan Kelas, karena satu kelas berisi banyak mahasiswa dan riwayat kelas mahasiswa dicatat per tahun ajaran.
| Kolom | Deskripsi |
|---|---|
| id | ID unik baris keanggotaan |
| mahasiswa_id | FK → `Users` (role = mahasiswa) |
| kelas_id | FK → `Kelas` |
| tahun_ajaran | Tahun ajaran keanggotaan mahasiswa pada kelas tsb (mis. "2025/2026") |

> Kombinasi (`mahasiswa_id`, `kelas_id`, `tahun_ajaran`) sebaiknya bersifat unik. Pendaftaran (enroll) oleh Admin (FR-08) membuat satu baris baru pada tabel ini.

**Tabel: `Mata_Kuliah`**
Menyimpan data mata kuliah yang dibuat Admin.
| Kolom | Deskripsi |
|---|---|
| id | ID unik mata kuliah |
| kode_mk | Kode mata kuliah (mis. "MI-301") |
| name | Nama mata kuliah (mis. "Perancangan Basis Data") |
| sks | Jumlah SKS mata kuliah |
| semester | Semester mata kuliah pada kurikulum |
| created_by | FK → Users (admin pembuat) |
| created_at | Waktu pembuatan data mata kuliah |

**Tabel: `Perkuliahan`**
Merepresentasikan penugasan/entitas pusat: Dosen X mengajar Mata Kuliah Y pada Kelas Z, untuk semester & tahun ajaran tertentu. Ditentukan oleh Admin.
| Kolom | Deskripsi |
|---|---|
| id | ID unik penugasan |
| mata_kuliah_id | FK → `Mata_Kuliah` |
| lecturer_id | FK → `Users` (role = dosen) |
| kelas_id | FK → `Kelas` |
| semester_aktif | Semester berjalan saat penugasan ini aktif (mis. "Ganjil"/"Genap") |
| tahun_ajaran | Tahun ajaran penugasan ini berlaku (mis. "2025/2026") |
| assigned_by | FK → Users (admin yang menugaskan) |
| created_at | Waktu penugasan dibuat |

> Kombinasi (`mata_kuliah_id`, `lecturer_id`, `kelas_id`) sebaiknya bersifat unik agar tidak terjadi duplikasi penugasan. Satu `lecturer_id` dapat muncul pada banyak baris `Perkuliahan` (mendukung kebutuhan "dosen bisa ditugaskan ke banyak kelas").

**Tabel: `Modules`**
Menyimpan judul materi (wadah struktural) yang dibuat dosen, terikat pada suatu penugasan Mata Kuliah–Kelas. Tidak lagi menyimpan satu file dokumen utuh — file fisik disimpan per Subbab (lihat tabel `Subchapters`).
| Kolom | Deskripsi |
|---|---|
| id | ID unik materi |
| perkuliahan_id | FK → `Perkuliahan` (menentukan dosen pembuat, mata kuliah, dan kelas tujuan materi) |
| title | Judul modul (mis. "Modul Perancangan Basis Data"), diinput manual oleh Dosen |
| content_text | Teks agregat seluruh Bab di dalamnya, dihasilkan otomatis (concat) saat Dosen memfinalisasi Modul — basis generasi soal tingkat Modul |
| file_path | Lokasi berkas fisik materi modul (jika ada) |
| is_finalized | Penanda apakah Dosen sudah memfinalisasi Modul (siap untuk generate soal level Modul) |
| created_at | Waktu materi dibuat |

**Tabel: `Chapters`** *(Bab — dibuat manual oleh Dosen)*
Menyimpan unit Bab yang judul & urutannya diinput langsung oleh Dosen, sebagai wadah bagi Subbab-Subbab di dalamnya.
| Kolom | Deskripsi |
|---|---|
| id | ID unik bab |
| module_id | FK → `Modules` |
| order_number | Urutan bab dalam modul (1, 2, 3, ...), ditentukan Dosen saat membuat Bab |
| title | Judul bab, diinput manual oleh Dosen (mis. "Bab 1: Normalisasi Basis Data") |
| content_text | Teks agregat seluruh Subbab di dalamnya, dihasilkan otomatis (concat) saat Dosen memfinalisasi Bab — basis generasi soal tingkat Bab |
| is_finalized | Penanda apakah Dosen sudah memfinalisasi Bab (siap untuk generate soal level Bab) |
| created_at | Waktu bab dibuat |

**Tabel: `Subchapters`** *(Subbab — file diunggah manual oleh Dosen per unit)*
Menyimpan unit Subbab beserta file materi yang diunggah Dosen; `content_text` diisi lewat ekstraksi teks non-AI dari file tersebut.
| Kolom | Deskripsi |
|---|---|
| id | ID unik subbab |
| chapter_id | FK → `Chapters` |
| order_number | Urutan subbab dalam bab (1.1, 1.2, ...), ditentukan Dosen saat mengunggah |
| title | Judul subbab, diinput manual oleh Dosen |
| content_path | Lokasi file fisik (PDF/Docx) yang diunggah Dosen untuk Subbab ini |
| content_text | Teks hasil ekstraksi non-AI (python-docx/pdfplumber) dari `content_path`, dipakai sebagai basis generasi soal tingkat Subbab dan materi bacaan mahasiswa |
| created_at | Waktu subbab dibuat/diunggah |

**Tabel: `Questions`** *(diperbarui — mendukung PG & Esai, tertaut ke level segmen)*
Menyimpan butir soal hasil generasi AI yang telah melalui tahap verifikasi dosen.
| Kolom | Deskripsi |
|---|---|
| id | Nomor identifikasi unik untuk setiap butir pertanyaan |
| segment_level | Level asal soal: `subchapter`, `chapter`, atau `module` |
| subchapter_id | FK → `Subchapters`, diisi jika `segment_level = subchapter` (nullable) |
| chapter_id | FK → `Chapters`, diisi jika `segment_level = chapter` (nullable) |
| module_id | FK → `Modules`, diisi jika `segment_level = module` (nullable) |
| question_type | Tipe soal: `pg` (pilihan ganda) atau `essay` |
| question_text | Butir soal, dirancang untuk memicu strategi Retrieval Practice |
| options | Daftar opsi jawaban (khusus `question_type = pg`), disimpan dalam format JSON/JSONB |
| correct_option | Kunci jawaban benar untuk soal PG (khusus `question_type = pg`) |
| answer_key | Teks jawaban ideal hasil ekstraksi AI (khusus `question_type = essay`) |
| answer_embedding | Vektor numerik hasil pemrosesan IndoBERT dari kunci jawaban esai (khusus `question_type = essay`) |
| is_validated | Penanda apakah soal sudah diperiksa dan disetujui oleh dosen untuk dipublikasikan |
| created_at | Waktu pembuatan data soal |

> Catatan desain: tepat satu dari `subchapter_id` / `chapter_id` / `module_id` yang terisi, sesuai nilai `segment_level` — merepresentasikan soal Subbab (10 PG + 5 Esai per subbab), soal Bab (15 PG + 7 Esai per bab), atau soal Modul/keseluruhan materi (30 PG + 10 Esai per modul).

**Tabel: `Quiz_Attempts`**
Mencatat setiap usaha mahasiswa dalam menjawab kuis (PG maupun Esai) per butir soal.
| Kolom | Deskripsi |
|---|---|
| id | ID unik percobaan |
| student_id | FK → Users (mahasiswa) |
| question_id | FK → Questions |
| student_answer | Input jawaban mahasiswa (pilihan opsi untuk PG, teks esai untuk Esai) |
| similarity_score | Skor Cosine Similarity terhadap kunci jawaban (khusus soal esai; null untuk PG) |
| is_correct | Penanda biner: hasil exact-match untuk PG, atau hasil ambang batas skor kemiripan untuk Esai |
| created_at | Waktu submit jawaban |

**Tabel: `Test_Attempts`** *(baru — mencatat riwayat per sesi pengerjaan ujian)*
Mencatat ringkasan satu sesi pengerjaan ujian utuh (Subbab, Bab, atau Modul) beserta snapshot JSON detail hasil evaluasi per nomor.
| Kolom | Deskripsi |
|---|---|
| id | ID unik sesi pengerjaan ujian |
| student_id | FK → `Users` (role = mahasiswa) |
| segment_level | Level segmen yang diuji: `subchapter`, `chapter`, `module`, atau `pretest` |
| segment_ref_id | ID segmen terkait (`Subchapters.id` / `Chapters.id` / `Modules.id`) |
| title | Judul ujian (mis. "Ujian Subbab: Definisi Basis Data") |
| course_name | Nama Mata Kuliah terkait |
| score_percentage | Skor akhir persentase (0.0 - 100.0) |
| is_passed | Penanda kelulusan biner (true jika `score_percentage` >= 70.0) |
| correct_count | Jumlah butir soal yang dijawab benar |
| total_questions | Total jumlah butir soal pada sesi ujian tersebut |
| details_json | Snapshot JSON rinci per nomor: teks soal, opsi, jawaban mahasiswa, kunci jawaban, skor IndoBERT, & nilai per nomor |
| created_at | Waktu penyelesaian pengerjaan ujian |

**Tabel: `Schedules`**
Mengelola logika SM-2 untuk menentukan waktu pengulangan materi yang optimal, per segmen.
| Kolom | Deskripsi |
|---|---|
| id | ID unik entri jadwal |
| student_id | FK → Users (mahasiswa) |
| segment_level | Level segmen yang dijadwalkan: `subchapter`, `chapter`, atau `module` |
| segment_ref_id | ID segmen terkait (mengacu ke `Subchapters.id`/`Chapters.id`/`Modules.id` sesuai `segment_level`) |
| easiness_factor | Koefisien tingkat kemudahan segmen bagi mahasiswa tertentu (parameter krusial SM-2) |
| interval | Jarak waktu dalam hari sebelum segmen tersebut muncul kembali di Daily Review |
| repetition_count | Jumlah frekuensi keberhasilan pengulangan secara berturut-turut |
| next_review | Tanggal spesifik kapan segmen harus ditampilkan kembali untuk menjaga retensi memori |
| is_passed | Penanda biner status kelulusan pengulangan segmen |

**Tabel: `Reflections`**
Menyimpan catatan metakognitif mahasiswa untuk memperkuat pemahaman melalui teknik elaborasi.
| Kolom | Deskripsi |
|---|---|
| id | Identitas unik untuk setiap catatan refleksi mandiri |
| student_id | Referensi mahasiswa yang menuliskan refleksi tersebut |
| segment_level | Level segmen yang direfleksikan: `subchapter`, `chapter`, atau `module` |
| segment_ref_id | ID segmen terkait |
| content | Deskripsi atau ulasan mahasiswa tentang keterkaitan materi dengan pengetahuan yang sudah dimiliki |
| is_initial_priming | Penanda biner: `true` jika merupakan input modal pemikiran awal sebelum membaca materi (Longtext Priming), `false` jika refleksi pasca-ujian |
| created_at | Catatan waktu saat mahasiswa melakukan aktivitas elaborasi |

**Tabel: `Tugas`** *(baru — modul penugasan konvensional, terpisah dari alur Materi/Soal AI)*
Menyimpan tugas yang dibuat Dosen pada suatu Perkuliahan (Mata Kuliah × Kelas). Berbeda dari `Questions` (soal PG/Esai hasil generasi AI yang tertaut ke segmen Materi), `Tugas` adalah penugasan bebas-bentuk yang dikerjakan mahasiswa di luar siklus *retrieval practice* segmen materi.
| Kolom | Deskripsi |
|---|---|
| id | ID unik tugas |
| perkuliahan_id | FK → `Perkuliahan` |
| judul | Judul tugas |
| deskripsi | Deskripsi/instruksi tugas |
| segment_level | Level segmen materi yang ditugaskan (`subchapter`, `chapter`, `module`, atau `null`) |
| segment_ref_id | ID segmen materi yang ditugaskan (nullable) |
| deadline | Batas waktu pengumpulan |
| created_at | Waktu tugas dibuat |

**Tabel: `Pengumpulan_Tugas`** *(baru)*
Menyimpan jawaban/berkas yang dikumpulkan mahasiswa untuk suatu Tugas, beserta nilai & feedback manual dari Dosen.
| Kolom | Deskripsi |
|---|---|
| id | ID unik pengumpulan |
| tugas_id | FK → `Tugas` |
| mahasiswa_id | FK → `Users` (role = mahasiswa) |
| file_path | Lokasi berkas jawaban yang diunggah mahasiswa |
| waktu_kumpul | Waktu mahasiswa mengumpulkan tugas |
| nilai | Nilai yang diberikan Dosen (manual, bukan penilaian otomatis IndoBERT/Cosine Similarity) |
| feedback | Catatan/umpan balik manual dari Dosen atas pengumpulan tugas |

> Catatan cakupan: modul `Tugas`/`Pengumpulan_Tugas` dinilai **manual oleh Dosen** dan berjalan independen dari modul Materi (Modul/Bab/Subbab) serta modul Soal AI (Questions/Quiz_Attempts) yang menjadi inti sistem *Make It Stick*. Penambahan ini mengikuti struktur LMS umum (lihat referensi struktur di awal dokumen) dan **tidak mengubah** alur pembentukan struktur maupun upload Materi pada bagian 3.2 dan 7.1.

---

## 7. Desain Algoritma & Perhitungan

Proses pembentukan struktur dan parsing materi pada rancangan final:

1. **Pembuatan struktur manual oleh Dosen**: Dosen membuat judul Modul, lalu membuat satu atau lebih Bab (judul + urutan) di dalam Modul tersebut, lalu menambahkan unit Subbab di dalam Bab yang bersangkutan melalui dua opsi masukan: mengunggah berkas dokumen (**PDF, Docx, atau TXT**) ATAU menginput/mengetikkan teks materi secara langsung (*raw text input*). Tidak ada proses deteksi batas segmen — batas Bab/Subbab murni ditentukan oleh keputusan Dosen.
2. **Ekstraksi teks non-AI, 4-Lapis Deteksi PDF, & Penanganan Teks Langsung**: apabila Dosen mengunggah berkas, sistem mengekstrak teksnya menggunakan `python-docx` (untuk Docx) atau pembaca teks UTF-8 (untuk TXT). Khusus berkas **PDF**, sistem menjalankan **4-lapis deteksi**: (a) PDF Bookmark/TOC, (b) Bold+Regex hybrid (paling akurat untuk dokumen akademik Indonesia), (c) Font-size heuristic, dan (d) Regex fallback.
3. **Filter Non-Materi / Frontmatter Otomatis (`is_non_material_section`)**: Sistem memeriksa setiap judul segmen/heading terhadap kumpulan pola regex (`NON_MATERIAL_PATTERNS`). Bagian pendahuluan seperti *Hak Cipta, Sanksi Pelanggaran, Copyright, Kata Pengantar, Prakata, Lembar Pengesahan, Daftar Penyusun, Daftar Isi, Glosarium, Daftar Pustaka*, dsb. secara otomatis diafkir agar tidak dijadikan Bab/Subbab materi.
4. **Ekstraksi Gambar Inline & Web Reader Pipeline**: Gambar yang tersemat di dalam berkas Docx/PDF diekstrak secara otomatis, disimpan ke `storage/uploads/images/` via `_save_image_bytes()`, dan disisipkan sebagai tag `<img src="...">` (`_make_img_tag()`) di dalam `content_text` agar tampil utuh pada reader web.
5. **Smart Line Joining & Pembersihan Judul Bab**: Logika `_smart_join_lines` menyambungkan ganti baris pada PDF tanpa merusak format list item atau blok kode, sementara `clean_chapter_title` membersihkan prefix "BAB 1:", "BAB I -", dsb. dari judul Bab.
6. Hasil ekstraksi disimpan langsung sebagai `content_text` pada baris `Subchapters` yang bersangkutan.
7. `content_text` pada level `Chapters` dan `Modules` dihasilkan melalui **agregasi (concatenation) otomatis** dari `content_text` unit-unit di bawahnya, dipicu saat Dosen menekan tombol "Finalisasi Bab"/"Finalisasi Modul".

### 7.2 Generasi Soal Berjenjang (Multi-AI Cascade & NLP Lokal KeyBERT)
Dosen dapat memicu generasi soal secara independen pada tiap level segmen: untuk **Subbab**, segera setelah `content_text` Subbab tersimpan; untuk **Bab**, setelah Bab difinalisasi; atau untuk **Modul/keseluruhan materi**, setelah Modul difinalisasi. Pada tiap pemicuan, sistem mengeksekusi arsitektur Multi-AI Cascade dengan fallback ke `LightweightQuestionGenerator` (`question_generation.py` & `ai_generator.py`):

| Level Segmen | Sumber Konteks (`content_text`) | Soal PG | Soal Esai |
|---|---|---|---|
| Subbab | Isi 1 subbab | 10 | 5 |
| Bab | Gabungan seluruh subbab dalam 1 bab | 15 | 7 |
| Modul (Keseluruhan Materi) | Gabungan seluruh bab dalam 1 modul | 30 | 10 |

- **Soal PG**: Dibentuk dengan teknik Cloze deletion berbasis kata kunci relevan hasil ekstraksi **KeyBERT** (`paraphrase-multilingual-MiniLM-L12-v2`). Pengecoh (distractor) dicari secara semantik menggunakan cosine similarity antar-embedding istilah lain dalam materi.
- **Soal Esai**: Dibentuk menggunakan template berjenjang berbasis kata kunci dan ekstraksi kalimat konteks dengan kunci jawaban ideal (`answer_key`) yang diekstrak secara akurat dari kalimat asli sumber materi.

### 7.3 Cosine Similarity & Optimasi Performa Scoring Esai (IndoBERT)
Digunakan untuk mengukur kemiripan makna antara embedding kunci jawaban pakar (A) dan jawaban esai mahasiswa (B):

```
similarity(A, B) = (A · B) / (‖A‖ × ‖B‖)
```

- **Eksekusi Asinkron Thread Pool**: Pemanggilan inferensi IndoBERT dibungkus dalam `asyncio.to_thread` (`async_compute_embedding` & `async_compute_embeddings_batch`) pada router FastAPI agar tidak memblokir event loop utama server.
- **Multithreading CPU & Warmup JIT**: Pengaturan thread CPU (`torch.set_num_threads`) disesuaikan dengan core server, dan JIT Warmup dijalankan saat startup aplikasi untuk mengeliminasi latensi pada pengerjaan ujian pertama kali.
- **Fallback Fast Scorer**: Jika model PyTorch/SentenceTransformer lokal mengalami kendala, sistem beralih secara otomatis ke pemrosesan TF-IDF berbasis `numpy` cepat.

### 7.4 Algoritma SuperMemo 2 (SM-2)
Digunakan untuk menghitung jadwal pengulangan personal **per segmen** (Subbab/Bab/Modul) berdasarkan 4 parameter: **quality** (kualitas ingatan, diturunkan dari agregasi skor PG + Esai pada segmen tsb), **repetitions**, **easiness factor**, dan **interval**.

Logika umum:
- Jika kualitas hafalan buruk → interval direset (mis. ke 1 hari) agar segmen diulang lebih cepat.
- Jika kualitas hafalan baik → *easiness factor* meningkat, interval berikutnya diperpanjang secara adaptif.
- Output algoritma memperbarui: `interval`, `repetition_count`, `easiness_factor`, dan `next_review` pada tabel `Schedules`, per baris (per `student_id` + `segment_level` + `segment_ref_id`).

### 7.5 Spearman Rank Correlation Coefficient (SRCC) — untuk validasi kualitas AI
Digunakan pada tahap pengujian (bukan runtime), membandingkan peringkat nilai esai dosen (manual) vs peringkat nilai AI:

```
ρ = 1 − (6 Σ dᵢ²) / (n(n² − 1))
```
di mana `dᵢ` = selisih peringkat nilai dosen dan AI untuk sampel ke-i, `n` = jumlah sampel.

### 7.6 System Usability Scale (SUS) — untuk pengujian usability
10 item kuesioner Likert 1–5. Item ganjil dihitung `(skor − 1)`, item genap dihitung `(5 − skor)`, dijumlahkan lalu dikali 2,5 untuk mendapat rentang skor 0–100. Ambang batas rata-rata kelayakan: **68** (SD 12,5).

---

## 8. Desain API (Endpoint) — Ringkasan Modular

Dibangun bertahap per inkremen menggunakan FastAPI:

| Kategori Endpoint | Contoh Fungsi |
|---|---|
| Auth | Login, validasi kredensial |
| Admin — Akun | **CRUD** akun Dosen (create/list/detail/update/delete-nonaktifkan), **CRUD** akun Mahasiswa |
| Admin — Master Data | **CRUD** Kelas, **CRUD** Mata Kuliah |
| Admin — Keanggotaan & Penugasan | **CRUD** keanggotaan Mahasiswa–Kelas (`Mahasiswa_Kelas`), **CRUD** tautan Dosen–Mata Kuliah, **CRUD** penugasan Perkuliahan (dosen+mata kuliah+kelas), lihat daftar penugasan |
| Dosen — Dashboard | Ambil ringkasan performa retensi mahasiswa (utama) & info pendukung lain |
| Dosen — Kelas | Lihat daftar Kelas milik dosen (card, filter per Mata Kuliah), lihat detail Kelas (tabel mahasiswa + info Mata Kuliah/daftar Materi) |
| Dosen — Matakuliah | Lihat daftar Mata Kuliah milik dosen, lihat detail Mata Kuliah |
| Dosen — Materi & Struktur | Buat Modul (judul), buat Bab (judul & urutan), upload file/input teks per Subbab (trigger ekstraksi teks non-AI), edit/reorder Bab & Subbab, finalisasi Bab/Modul, hapus Modul (cascade delete) |
| Dosen — Soal | Trigger generate soal PG & Esai per segmen (**AI & KeyBERT NLP**) — dapat dipanggil per Subbab, Bab, atau Modul, edit soal/opsi jawaban, **hapus soal**, **tambah soal manual**, approve/reject soal, publish soal |
| Dosen — Tugas | **CRUD** Tugas per Perkuliahan, lihat daftar Pengumpulan Tugas, beri nilai & feedback manual per pengumpulan |
| Mahasiswa — Materi | Ambil daftar Bab/Subbab (sesuai kelas & mata kuliah terdaftar), ambil isi bacaan per Subbab |
| Mahasiswa — Sesi Belajar | Ambil soal pre-test, submit post-test per Subbab, submit tes per Bab, submit tes per Modul, submit refleksi |
| Mahasiswa — Spaced Repetition | Ambil daftar kuis Daily Review (dikelompokkan per segmen), submit jawaban kuis pengulangan |
| Mahasiswa — Tugas | Lihat daftar Tugas per Perkuliahan, unggah Pengumpulan Tugas, lihat nilai & feedback |
| Penilaian | Endpoint internal untuk scoring PG (exact match) dan Esai (IndoBERT + Cosine Similarity) |
| Dashboard | Ringkasan master data (admin), statistik retensi (utama) & info pendukung per kelas & per segmen (dosen), riwayat & jadwal (mahasiswa) |

---

## 9. Desain UI/UX

### 9.1 Gaya Arsitektur Antarmuka & Sistem Komponen UI

- **Layout Flush Reader & Topbar Minimalis (60px)** — antarmuka pembacaan materi Mahasiswa (`materi.html`) dan Dosen (`materi_detail.html`) menggunakan **tata letak 3-kolom menempel tanpa sela (*flush attached 3-pane layout*)** antara Sidebar Kiri, Area Konten Tengah, dan Sidebar Kanan. Topbar bawaan dashboard (70px) digantikan secara khusus oleh **Header Reader Minimalis (60px)** yang berisi tombol kembali (*Arrow Back*) dan nama Mata Kuliah. Sidebar Kanan menempel secara presisi pada batas bawah Topbar Reader (`top: 60px`) dan membentang penuh hingga batas paling bawah layar (`height: calc(100vh - 60px)`).
- **Sistem Minimalis List Item Sidebar Kanan** — seluruh item list pada pohon daftar isi sidebar kanan disajikan secara minimalis dengan **hanya menampilkan teks judul item saja**, tanpa ikon tambahan (buku, kilat, trofi, medali, gembok) dan tanpa lencana/badge (*badge success, warning, info, Terkunci, Lulus*). Seluruh warna background item list dihilangkan (`background: transparent;`) dan garis samping dihilangkan (`border-left: none;`). Item yang sedang aktif disajikan dengan latar belakang abu-abu transparan yang halus (`background: rgba(0, 0, 0, 0.07);`).
- **Sistem Riwayat Pengerjaan Ujian per Sesi & Detail History Page (`/student/history/{attempt_id}`)** — tabel riwayat pada Dashboard Mahasiswa dikelompokkan **per sesi pengerjaan ujian (`TestAttempt`)**, menampilkan Nama Ujian/Test, Nama Mata Kuliah, Waktu Pengerjaan, Status & Nilai Akhir (lencana `LULUS (≥70)` / `TIDAK LULUS (<70)`), serta tombol aksi **"Lihat Detail History 🔍"**. Mengklik tombol aksi mengarahkan mahasiswa ke halaman **Detail History Ujian (`/student/history/{attempt_id}`)**, yang menampilkan rincian evaluasi lengkap per butir soal: teks pertanyaan, jenis soal (PG/Esai), jawaban mahasiswa, kunci jawaban/penjelasan, skor kemiripan IndoBERT (esai), serta nilai per nomor.
- **Multi-Page Application (MPA)** — setiap halaman/fitur dirender sebagai halaman terpisah dengan reload/navigasi server-rendered atau route terpisah (bukan Single Page Application/SPA berbasis satu shell dengan client-side routing). Pendekatan ini dipilih agar struktur navigasi konsisten dengan struktur data yang hierarkis (Kelas → Mata Kuliah → Modul → Bab → Subbab) dan lebih sederhana untuk diintegrasikan dengan backend FastAPI yang render/serve halaman per rute.
- **Sistem Ikon Vektor Modern (Lucide Icons — `lucide.dev`)** — seluruh elemen ikon navigasi, status badge, tombol aksi, dan indikator hierarki menggunakan library ikon vektor Lucide yang seragam (`layout-dashboard`, `user-check`, `users`, `school`, `book-open`, `git-fork`, `clipboard-list`, `flame`, `zap`, `bot`, `list`, `chevron-down`, `chevron-right`, `chevron-left`, `check-circle-2`).
- **Sistem Collapse & Animasi Transisi Halus (60fps GPU-Accelerated)**:
  1. **Sidebar Utama Kiri**: Tombol ciut/kembang (`sidebarToggleBtn`) berada di posisi paling bawah sidebar di bawah menu terakhir dengan spasi vertikal khusus (`margin-top: auto; padding-top: 40px`). Transisi mengecilkan lebar dari 260px ke 72px menggunakan `0.35s cubic-bezier(0.4, 0, 0.2, 1)` dan statusnya tersimpan di `localStorage`.
  2. **Sidebar Kanan (Platform Dicoding Style)**: Tombol lingkaran gelap (`.right-sidebar-toggle-btn`) berada di pojok kiri atas kartu sidebar kanan. Saat diciutkan, sidebar kanan memudar (`opacity: 0`) dan menggeser ke kanan (`translateX(40px)`) dengan transisi grid column `0.4s cubic-bezier`, berubah menjadi **tab kapsul melayang di pinggir kanan (`right: 0`, `border-radius: 24px 0 0 24px`)** bertanda ikon Lucide List (`<i data-lucide="list"></i>`).
  3. **Collapse Hierarki Bertingkat (Modul & Bab)**: Setiap header Modul DAN header Bab (`.accordion-chapter-header`) memiliki ikon chevron interaktif yang berputar 90 derajat secara halus (`transform: rotate(-90deg)`) saat menciutkan/mengembangkan isinya (`max-height: 0` → `2500px`).
- **Layout Dashboard dengan Sidebar Kiri** — seluruh antarmuka (Admin, Dosen, maupun Mahasiswa) mengikuti pola tata letak dashboard standar:
  - **Sidebar (kiri, fixed/collapsible)** — berisi menu navigasi utama sesuai peran pengguna yang sedang login.
  - **Topbar (atas)** — identitas pengguna, notifikasi (mis. pengingat kuis pengulangan jatuh tempo), dan tombol logout.
  - **Area Konten (kanan, utama)** — tempat rendering halaman aktif (tabel data, form, materi bacaan, atau kuis) sesuai menu sidebar yang dipilih.
  - Pada tampilan **mobile**, sidebar berubah menjadi menu yang dapat disembunyikan/ditampilkan (off-canvas/hamburger menu) agar tetap ringkas di layar sempit, namun struktur navigasi (daftar menu) tetap sama dengan versi desktop.

**Struktur menu sidebar per peran:**

| Peran | Menu Sidebar |
|---|---|
| Admin | Dashboard, Manajemen User (Tab Dosen & Tab Mahasiswa), Manajemen Kelas (Card Rapat + Import CSV/Excel), Mata Kuliah |
| Dosen | Dashboard, Kelas (Submenu Dropdown per Matkul `- Matkul 1..n`), Tugas (Submenu Dropdown per Matkul `- Matkul 1..n`) |
| Mahasiswa | Dashboard (Diagram Retensi + Timer + Blocking Modal), Kelas (Tab Kelas & Tab Mata Kuliah), Tugas (Tab Saat Ini & Tab Riwayat), Daily Review (Tab Kuis Saat Ini & Tab Riwayat) |

### 9.2 Halaman per Peran — Admin, Dosen, & Mahasiswa

Perancangan tampilan difokuskan pada dua versi (desktop & mobile) dengan halaman utama sebagai berikut:

| Halaman | Peran | Versi |
|---|---|---|
| Dashboard Admin | Admin | Desktop |
| Manajemen User (Tab Dosen & Tab Mahasiswa) | Admin | Desktop |
| Profil User (Dosen: Matkul Diampu; Mahasiswa: Retensi & Tabel Riwayat) | Admin | Desktop |
| Manajemen Kelas (Card Rapat + Detail Kelas + Import CSV/Excel) | Admin | Desktop |
| Manajemen Mata Kuliah & Penautan | Admin | Desktop |
| Dashboard Dosen (Retensi Mahasiswa Utama) | Dosen | Desktop |
| Kelas Dosen per Matkul (Tab Kelas: Mhs + Detail Profil; Tab Modul: CRUD Materi) | Dosen | Desktop |
| Tugas Dosen per Matkul (Tab Aktif & Selesai; Menugaskan Standalone Segment + Deadline) | Dosen | Desktop |
| Dashboard Mahasiswa (Diagram Retensi + Timer + Blocking Modal Daily Review) | Mahasiswa | Mobile & Desktop |
| Kelas Mahasiswa (Tab Kelas: Read-only Mhs; Tab Mata Kuliah: Riwayat Belajar & Button Belajar) | Mahasiswa | Mobile & Desktop |
| Longtext Priming Modal (Input Pemikiran Sebelum Belajar) | Mahasiswa | Mobile & Desktop |
| Baca Materi & Reader 3-Pane Flush (Topbar 60px Minimalis, List Tree Text-only) | Mahasiswa | Mobile & Desktop |
| Pengerjaan Kuis (PG & Esai, minimal lulus 70%) | Mahasiswa | Mobile & Desktop |
| Detail History Ujian (`/student/history/{id}`, evaluasi per nomor) | Mahasiswa | Mobile & Desktop |
| Tugas Mahasiswa (Tab Tugas Saat Ini & Tab Riwayat Tugas) | Mahasiswa | Mobile & Desktop |
| Daily Review (Tab Kuis Saat Ini & Tab Riwayat 10 entry pagination) | Mahasiswa | Mobile & Desktop |

### 9.2A Struktur Halaman Dosen & Mahasiswa

Navigasi Dosen terdiri dari **3 halaman utama**, masing-masing dengan halaman turunan (drill-down):

**1. Dashboard**
Menampilkan **performa retensi mahasiswa sebagai informasi paling utama** (mis. grafik/ringkasan retensi per kelas/segmen ditempatkan paling menonjol), diikuti informasi pendukung lain (ringkasan jumlah Kelas & Mata Kuliah yang diampu, Tugas yang perlu dinilai, soal AI menunggu validasi, dsb).

**2. Kelas**
- Halaman daftar: menampilkan seluruh **Kelas** yang ditugaskan kepada Dosen dalam bentuk **card**. Jika Dosen mengampu lebih dari satu Mata Kuliah, daftar dapat **difilter berdasarkan Mata Kuliah**.
- Turunan — Detail Kelas (diakses dengan klik card): berisi (a) **tabel** informasi Mahasiswa pada kelas tsb, dan (b) **area konten** informasi Mata Kuliah yang ditugaskan pada kelas tsb, termasuk daftar Materi (Modul/Bab). Klik salah satu item Materi mengarahkan ke halaman **Detail Mata Kuliah**.

**3. Matakuliah**
- Halaman daftar: menampilkan seluruh **Mata Kuliah** yang ditugaskan kepada Dosen.
- Turunan 1 — Detail Mata Kuliah (`matakuliah_detail.html`): dikembangkan dalam **layout full-width** yang bersih tanpa sidebar kanan, khusus menampilkan **Card Modul/Materi** yang ditambahkan. Seluruh badan kartu modul bersifat 100% *clickable* (`module-card-clickable`) dengan efek *hover lift* dan *glowing accent border*. Mengklik area kartu mana saja akan mengarahkan Dosen ke halaman **Detail Baca Materi Dosen** (`/lecturer/materi/{subchapter_id}`).
- Turunan 2 — Detail Baca Materi Dosen (`materi_detail.html`): menyajikan tampilan bacaan 2-kolom yang presisi identik dengan mahasiswa, dilengkapi:
  - **Area Konten Utama (Kiri)**: Teks materi hasil ekstraksi dengan spasi 1 enter per paragraf (`margin-bottom: 1.6em`), Pokok Konsep (*Make It Stick*) callout box, serta bilah generasi soal AI (`Generate Soal Subbab AI`).
  - **Sidebar Kanan Collapsible TOC (Struktur Dokumen & Pengelolaan Dosen)**:
    1. **Header 2-Baris**: Baris 1 berisi tombol collapse lingkaran (`>`) dengan spacing 16px; Baris 2 berisi 3 tombol aksi: `Edit Structure`, `+ Bab`, dan `+ Subbab`.
    2. **Mode Edit Structure**: Tombol `Edit Structure` mengaktifkan tombol ikon edit (`<i data-lucide="edit-3"></i>`) berwarna emas di ujung kanan setiap baris Bab dan Subbab. Mengklik ikon edit memicu modal pop-up berbasis HTML5 Data-Attributes (`data-chap-*`, `data-sub-*`) untuk memperbarui judul atau teks/file materi secara langsung.
    3. **Pohon Dokumen & Menu Ujian Minimalis**: Accordion bertingkat (Modul → Bab → Subbab) dengan chevron collapse GPU-accelerated, entri menu hasil generate soal ("Ujian Subbab/Bab/Modul"), tanpa ikon tambahan/badge dan tanpa penomoran awalan angka depan judul subbab agar tampilan bersih.

> Catatan: proposal asli belum menyertakan mockup untuk halaman Admin serta halaman Kelas (list & detail), Matakuliah (list & detail dengan sidebar struktur accordion), dan Tugas — halaman-halaman ini merupakan penambahan/penyesuaian baru dan perlu dirancang mockup-nya pada tahap implementasi, mengikuti pola layout dashboard bersidebar pada bagian 9.1 di atas. Alur teknis pembentukan struktur & upload Materi (3.2, 5.3, 7.1) **tidak berubah** — bagian ini hanya menata ulang bagaimana halaman tersebut dinavigasikan (Dashboard/Kelas/Matakuliah) dan bagaimana strukturnya divisualisasikan (sidebar kanan accordion & reader detail).

---

## 10. Strategi Pengujian (ringkas — lihat requirements.md untuk detail)

1. **Black Box Testing** (Boundary Value Analysis + Equivalence Partitioning) per fitur, per inkremen — termasuk validasi pembentukan struktur manual (Modul/Bab/Subbab), akurasi ekstraksi teks non-AI dari file yang diunggah, serta validasi kuantitas soal yang digenerasi per level segmen (10/5, 15/7, 30/10).
2. **Randomized Controlled Trial (RCT)** — desain PICOT untuk menguji efektivitas sistem terhadap retensi memori vs kelompok kontrol.
3. **SRCC** — validasi keselarasan penilaian AI vs dosen (soal esai).
4. **SUS** — evaluasi usability pada inkremen final (30 responden).

---

## 11. Perbedaan Posisi Rancangan (vs Penelitian Sejenis)

Berbeda dari penelitian-penelitian sejenis yang umumnya bertumpu pada eksperimen sains data untuk menguji performa model AI, Tugas Akhir ini mengadopsi metodologi **perancangan perangkat lunak Rapid Application Development (RAD)** untuk membangun **aplikasi utuh yang siap pakai** — bukan sekadar purwarupa eksperimental — dengan backend FastAPI + PostgreSQL, struktur materi terkurasi (Bab/Subbab dibentuk manual oleh Dosen untuk menjaga akurasi struktur & efisiensi resource), generasi soal berjenjang berbasis AI (PG & Esai) yang tetap mengikuti struktur tersebut, evaluasi retrieval practice berjenjang, penjadwalan adaptif per segmen (SM-2), dan dievaluasi melalui Black Box Testing dan SUS. Pemakaian AI generatif difokuskan secara sengaja pada tahap yang benar-benar membutuhkan kapabilitas generatif (soal & penilaian esai), sementara pembentukan struktur — tugas yang murah secara komputasi bila dilakukan manusia namun mahal bila diserahkan sepenuhnya ke model generatif untuk dokumen berukuran besar — diserahkan ke Dosen sebagai keputusan desain yang secara eksplisit mempertimbangkan efisiensi resource.
