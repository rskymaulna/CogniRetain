# Requirements Document

## CogniRetain — Sistem Pembelajaran Berbasis Natural Language Processing (NLP) dengan Prinsip *Make It Stick*
**Studi Kasus:** Mata Kuliah Perancangan Basis Data — Politeknik Negeri Fakfak

---

## 1. Ringkasan Proyek

**CogniRetain** adalah platform pembelajaran adaptif yang mengintegrasikan teknologi *Natural Language Processing* (NLP) dengan prinsip kognitif **Make It Stick** — yaitu *retrieval practice*, *spaced repetition*, dan *interleaved learning* — untuk meningkatkan retensi memori jangka panjang mahasiswa pada mata kuliah Perancangan Basis Data.

Struktur materi (Bab dan Subbab) **dibentuk secara manual oleh Dosen** sesuai pemahamannya terhadap materi, sementara sistem secara otomatis mengekstrak teks dari tiap file (PDF/Docx) yang diunggah per Subbab (tanpa AI) dilengkapi fitur penyaringan otomatis bagian non-materi (Hak Cipta, Kata Pengantar, Daftar Isi, dsb.) dan ekstraksi gambar inline ke web reader. Berdasarkan struktur yang telah dikurasi Dosen tersebut, sistem menghasilkan soal Pilihan Ganda (PG) dan Esai untuk setiap segmen menggunakan Multi-AI Provider Cascade dengan fallback lokal (**KeyBERT + SentenceTransformer**), menilai jawaban esai mahasiswa secara otomatis menggunakan model IndoBERT + Cosine Similarity, dan menjadwalkan pengulangan materi secara personal menggunakan algoritma **SuperMemo 2 (SM-2)**.

> **Catatan revisi:** Pendekatan awal (segmentasi Bab/Subbab otomatis berbasis AI atas satu dokumen utuh) diganti dengan pembentukan struktur manual oleh Dosen, karena pemrosesan AI untuk mendeteksi batas segmen pada materi berukuran ratusan halaman berpotensi menimbulkan beban komputasi dan biaya API yang besar, sementara akurasinya belum tentu melebihi keputusan manusia yang memang memahami struktur materinya sendiri. Selain itu, modul generasi soal menggunakan hierarki berjenjang Multi-AI Cascade dengan fallback offline (KeyBERT + SentenceTransformer).

---

## 2. Latar Belakang & Tujuan

### 2.1 Masalah yang Diselesaikan
- Sistem pembelajaran digital saat ini umumnya bersifat pasif (distribusi modul PDF/slide) tanpa strategi kognitif penguat memori.
- Mahasiswa cenderung *cramming* (belajar mendadak) menjelang ujian akibat tidak adanya mekanisme pengulangan terjadwal.
- Berdasarkan survei awal (35 responden), 68,6% mahasiswa mengalami kesulitan memahami dan mengingat materi; 97,1% mendukung fitur AI seperti soal otomatis dan penjadwalan ulasan otomatis.
- Materi ajar yang panjang dan tidak tersegmentasi menyulitkan mahasiswa untuk melakukan *retrieval practice* secara bertahap sesuai unit pemahaman yang wajar (per subbab/bab), sehingga evaluasi cenderung dilakukan sekaligus di akhir dan kurang efektif untuk *interleaved learning*.
- Segmentasi materi berukuran besar (ratusan halaman) secara otomatis menggunakan model AI generatif berpotensi memakan resource komputasi/biaya API yang signifikan, sehingga dibutuhkan pendekatan yang lebih efisien untuk membentuk struktur materi tanpa mengorbankan akurasi.

### 2.2 Tujuan Sistem
1. Mengembangkan sistem pembelajaran berbasis NLP untuk materi Basis Data.
2. Mengintegrasikan prinsip Make It Stick untuk memperkuat memori jangka panjang.
3. Meningkatkan retensi memori dan pemahaman konseptual mahasiswa melalui sistem yang dikembangkan.
4. Menyediakan mekanisme pembentukan struktur materi berjenjang (Bab/Subbab) yang dikurasi Dosen secara manual, sehingga evaluasi *retrieval practice* dapat dilakukan secara bertahap dan berjenjang, selaras dengan prinsip *interleaved learning*, tanpa membebani sistem dengan pemrosesan AI yang mahal untuk deteksi struktur.

### 2.3 Batasan
- Fokus pada mata kuliah Perancangan Basis Data.
- Prinsip yang diterapkan: *retrieval practice*, *spaced repetition*, *interleaved learning*.
- Pengujian dilakukan pada mahasiswa yang sedang menempuh mata kuliah tersebut.
- Struktur materi dibatasi pada dua tingkat granularitas: **Bab** dan **Subbab** (tidak mendukung sub-subbab/level lebih dalam), dibentuk secara manual oleh Dosen — bukan hasil deteksi otomatis oleh AI.

---

## 3. Aktor Sistem

| Aktor | Deskripsi Peran |
|---|---|
| **Admin** | Pengelola master data sistem. Melakukan operasi **CRUD** penuh atas akun Dosen dan Mahasiswa, data Kelas dan Mata Kuliah, keanggotaan Mahasiswa pada Kelas, tautan Dosen–Mata Kuliah, serta penugasan (Perkuliahan) Mata Kuliah–Dosen ke suatu Kelas. |
| **Dosen** | Kurator struktur materi & validator soal untuk mata kuliah yang ditugaskan kepadanya. Membentuk struktur materi secara manual (membuat Modul, membuat Bab, mengunggah file per Subbab), meninjau/mengedit/menyetujui soal hasil generasi AI (per Bab/Subbab/Modul), memantau progres retensi mahasiswa pada kelas-kelas yang diampu. Seorang Dosen dapat ditugaskan ke banyak Kelas dan/atau banyak Mata Kuliah. |
| **Mahasiswa** | *Active learner*, tergabung dalam satu Kelas. Membaca materi per Subbab/Bab, mengerjakan pre-test/post-test per segmen, mengerjakan kuis pengulangan (spaced repetition), mengisi refleksi mandiri. |

---

## 4. Functional Requirements

### 4.1 Modul Autentikasi
- **FR-01**: Sistem harus menyediakan halaman login dengan username & password untuk Admin, Dosen, dan Mahasiswa.
- **FR-02**: Sistem harus memvalidasi kredensial terhadap database sebelum memberikan akses.
- **FR-03**: Sistem harus mengarahkan pengguna ke dashboard sesuai peran (role) setelah login berhasil.

### 4.2 Modul Manajemen Master Data (Admin)
> **Catatan revisi:** seluruh operasi Admin pada modul ini bersifat **CRUD penuh (Create, Read, Update, Delete)**, bukan sekadar "tambah data" — mencakup melihat (list & detail), membuat, mengubah, dan menghapus/menonaktifkan setiap entitas master data.

- **FR-04**: Admin dapat melakukan operasi **CRUD** (menambah, melihat daftar/detail, mengubah, dan menghapus/menonaktifkan) akun **Dosen**.
- **FR-04B (Manajemen User & Profil User)**:
  - Antarmuka **Manajemen User** memisahkan akun Dosen dan Mahasiswa dengan menggunakan dua **Tab** utama (**Tab Dosen** dan **Tab Mahasiswa**).
  - Setiap baris/card user pada kedua tab dilengkapi tombol **"View"** yang mengarahkan ke halaman **Profil User**:
    - **Halaman Profil Dosen**: Menampilkan foto, nama lengkap, NIDN, dan daftar Mata Kuliah yang diampu.
    - **Halaman Profil Mahasiswa**: Menampilkan foto, nama lengkap, NIM, kelas, tahun masuk, semester aktif, **Diagram Performa Retensi Memori**, serta **Tabel Riwayat Belajar & Ujian** (yang dapat diklik untuk melihat detail riwayat evaluasi per nomor).
- **FR-05**: Admin dapat melakukan operasi **CRUD** (menambah, melihat daftar/detail, mengubah, dan menghapus/menonaktifkan) akun **Mahasiswa**.
- **FR-06**: Admin dapat melakukan operasi **CRUD** (membuat, melihat daftar/detail, mengubah, dan menghapus) data **Kelas**.
- **FR-06B (Manajemen Kelas Rapat & Detail Kelas)**:
  - Daftar Kelas disajikan dalam bentuk **card bersusun rapat menyerupai baris tabel**.
  - Mengklik salah satu card kelas mengarahkan Admin ke **Halaman Detail Kelas**, yang memuat: daftar mahasiswa terdaftar (dapat diklik untuk melihat Detail Profil Mahasiswa), tombol **Edit Kelas**, tombol **Delete Kelas**, tombol **Tambahkan Mahasiswa Terdaftar**, dan tombol **Create Mahasiswa Baru**.
- **FR-06C (Import Mahasiswa Bulk via CSV / Excel)**:
  - Admin dapat mendaftarkan/membuat akun banyak mahasiswa sekaligus ke dalam suatu kelas dengan mengunggah berkas **CSV atau Excel** yang berisi kolom: `Nama Mahasiswa`, `NIM`, `Kelas`, `Tahun Masuk`, dan `Semester saat ini`.
  - Sistem secara otomatis me-generate akun pengguna dengan `Username = NIM` dan `Password = NIM`, serta menyimpan seluruh data profil ke basis data.
- **FR-07**: Admin dapat melakukan operasi **CRUD** (membuat, melihat daftar/detail, mengubah, dan menghapus) data **Mata Kuliah**.
- **FR-07B (Detail Mata Kuliah & Penautan)**:
  - Halaman **Detail Mata Kuliah** memfasilitasi penautan Dosen ↔ Mata Kuliah ↔ Kelas (Perkuliahan) beserta operasi CRUD Mata Kuliah.
- **FR-08**: Admin dapat melakukan operasi **CRUD** atas keanggotaan Mahasiswa pada Kelas — mendaftarkan (enroll), melihat daftar anggota, mengubah (mis. memindah kelas), dan menghapus (unenroll) seorang Mahasiswa dari sebuah Kelas; satu Kelas dapat menampung banyak Mahasiswa, dicatat per tahun ajaran pada tabel `Mahasiswa_Kelas`.
- **FR-09**: Admin dapat melakukan operasi **CRUD** atas tautan **Dosen–Mata Kuliah** (menetapkan, melihat, mengubah, dan melepas dosen pengampu suatu mata kuliah).
- **FR-10**: Admin dapat melakukan operasi **CRUD** atas penugasan **Perkuliahan** (Dosen + Mata Kuliah yang sudah ditautkan → ke sebuah Kelas) — membuat, melihat, mengubah, dan menghapus/membatalkan satu penugasan unik (Dosen–Mata Kuliah–Kelas).
- **FR-11**: Seorang Dosen dapat memiliki lebih dari satu penugasan sekaligus, baik untuk kelas yang berbeda maupun mata kuliah yang berbeda (satu Dosen bisa ditugaskan ke banyak Kelas).
- **FR-12**: Admin dapat melihat daftar seluruh penugasan Dosen–Mata Kuliah–Kelas yang aktif (dengan opsi filter/pencarian), sebagai bagian dari operasi Read pada FR-10.

### 4.3 Modul Manajemen Materi & Pembentukan Struktur Manual (Dosen)
> **Catatan revisi:** subseksi ini semula berjudul "Manajemen Materi & Segmentasi Otomatis" dengan struktur Bab/Subbab dideteksi AI dari satu dokumen utuh. Pendekatan ini diganti dengan pembentukan struktur manual oleh Dosen untuk menghindari beban komputasi/biaya API yang besar pada materi berukuran ratusan halaman, sekaligus menjamin akurasi struktur 100% karena ditentukan langsung oleh pemilik konten.

- **FR-13**: Dosen hanya dapat melakukan operasi **CRUD** (membuat, melihat, mengubah, dan menghapus) materi (Modul/Bab/Subbab) untuk Mata Kuliah yang telah ditugaskan kepadanya oleh Admin — Create pada FR-14/FR-14B/FR-14C, Read melalui halaman Matakuliah (FR-53K), Update pada FR-19/FR-19B/FR-19C/FR-20, dan Delete pada FR-20C.
- **FR-14**: Dosen dapat membuat **Modul** (wadah materi) dengan menginput judul, pada suatu penugasan Mata Kuliah–Kelas tertentu.
- **FR-14B**: Dosen dapat membuat satu atau lebih **Bab** di dalam suatu Modul, dengan menginput judul dan urutan Bab secara manual.
- **FR-14C**: Dosen dapat menambahkan materi untuk tiap **Subbab** di dalam suatu Bab dengan dua opsi masukan: mengunggah berkas dokumen (**PDF, Docx, atau TXT**) ATAU menginput/mengetikkan teks secara langsung (*raw text input*) pada form editor Subbab, dengan menentukan judul dan urutan Subbab secara manual.
- **FR-15**: Sistem harus melakukan **ekstraksi teks non-AI** (mis. `python-docx` untuk Docx, `pdfplumber`/`PyMuPDF` untuk PDF, `utf-8` text reader untuk TXT) apabila Dosen memilih opsi unggah berkas, ATAU langsung menyimpan teks yang diketikkan jika Dosen memilih opsi masukan teks langsung — tanpa memanggil model generatif. Khusus dokumen PDF, ekstraksi mendukung 4-lapis deteksi (Bookmark/TOC, Bold+Regex hybrid, Font-size heuristic, dan Regex fallback).
- **FR-16**: Sistem harus melakukan **pembersihan teks ringan** (menghapus header/footer berulang, nomor halaman, dan whitespace berlebih) atas hasil ekstraksi berkas atau masukan teks langsung — **tanpa** stopword removal atau normalisasi agresif, agar teks tetap utuh untuk dibaca mahasiswa (lihat FR-37).
- **FR-16B (Filter Non-Materi / Frontmatter Otomatis)**: Sistem secara otomatis mendeteksi dan mengabaikan bagian pendahuluan/pelengkap non-materi (`is_non_material_section` / `NON_MATERIAL_PATTERNS`, seperti Hak Cipta, Sanksi Pelanggaran, Copyright, Kata Pengantar, Prakata, Lembar Pengesahan, Daftar Penyusun, Daftar Isi, Glosarium, Daftar Pustaka, dsb.) dari pelabelan Bab/Subbab agar tidak mengotori struktur materi pembelajaran.
- **FR-16C (Ekstraksi Gambar Inline & Rendering Web Reader)**: Sistem secara otomatis mengekstrak berkas gambar inline yang tersemat di dalam dokumen Docx/PDF, menyimpannya ke direktori media lokal (`storage/uploads/images/`), dan menyisipkan tag `<img src="...">` secara presisi di dalam `content_text` agar gambar/diagram materi tampil di antarmuka pembaca materi mahasiswa dan dosen.
- **FR-16D (Smart Line Joining & Pembersihan Judul Bab)**: Sistem menggunakan logika `_smart_join_lines` untuk menyambung kalimat PDF yang terpotong ganti baris tanpa merusak format daftar (bullet/list) atau blok kode, serta mengaplikasikan `clean_chapter_title` untuk membersihkan awalan "BAB 1:", "BAB I -", dsb. dari judul Bab agar judul tersimpan bersih.
- **FR-17**: *(dihapus — digantikan oleh FR-14B/FR-14C: struktur Bab/Subbab dibentuk manual oleh Dosen, bukan hasil deteksi otomatis sistem.)*
- **FR-18**: *(dihapus — tidak ada "hasil segmentasi" yang perlu ditampilkan untuk ditinjau, karena struktur sudah ditentukan Dosen sejak dibuat.)*
- **FR-19**: Dosen dapat **mengedit dan mengatur ulang (reorder)** struktur Bab/Subbab yang telah dibuatnya (mengubah judul, urutan, memindahkan Subbab antar Bab, atau menghapus Bab/Subbab) sebelum atau sesudah materi dipublikasikan.
- **FR-19B**: Dosen dapat **memfinalisasi** suatu Bab (menandai Bab tersebut lengkap/siap) setelah seluruh Subbab yang diinginkan telah diunggah; sistem akan menghasilkan `content_text` level Bab secara otomatis (agregasi/concat dari `content_text` seluruh Subbab di dalamnya).
- **FR-19C**: Dosen dapat **memfinalisasi** suatu Modul setelah seluruh Bab yang diinginkan telah difinalisasi; sistem akan menghasilkan `content_text` level Modul secara otomatis (agregasi dari `content_text` seluruh Bab di dalamnya).
- **FR-20**: Dosen dapat mengedit judul dan konten metadata materi (termasuk metadata Bab/Subbab) yang sudah dibuat/diunggah.
- **FR-20C**: Dosen dapat menghapus modul materi yang telah dibuat. Sistem secara otomatis akan melakukan *cascade delete* menghapus seluruh produk turunan dari materi tersebut secara permanen (soal AI, riwayat kuis, jadwal *spaced repetition*, refleksi mandiri, Bab/Subbab, berkas fisik dokumen per Subbab, dan berkas draf staging JSON soal terkait).

### 4.4 Modul Generasi Soal Otomatis Berjenjang (AI Engine — NLP)
- **FR-20D**: Dosen dapat **memicu secara eksplisit** proses generasi soal AI untuk salah satu dari tiga level segmen: satu **Subbab** (setelah Subbab tersebut diunggah/tersimpan `content_text`-nya, tanpa perlu menunggu finalisasi Bab/Modul), satu **Bab** (setelah Bab difinalisasi, FR-19B), atau satu **Modul/keseluruhan materi** (setelah Modul difinalisasi, FR-19C). Generate soal pada ketiga level ini dilakukan menggunakan Multi-AI Cascade / NLP lokal (**KeyBERT + SentenceTransformer**).
- **FR-21**: Sistem harus menganalisis teks materi secara semantik **pada tiap level segmen** (Subbab, Bab, dan keseluruhan Modul) untuk mengidentifikasi konsep kunci (entitas, definisi, relasi).
- **FR-22**: Sistem harus menghasilkan soal secara otomatis menggunakan Multi-AI Cascade & model NLP (**KeyBERT & SentenceTransformer** untuk Cloze deletion & pencarian distractor semantik + template terstruktur) dalam **dua tipe soal**: **Pilihan Ganda (PG)** dan **Esai singkat**, sebagai perwujudan strategi *retrieval practice*.
- **FR-23**: Sistem harus menghasilkan kuantitas soal sesuai tingkat segmen materi, dengan ketentuan sebagai berikut:

  | Tingkat Segmen | Jumlah Soal PG | Jumlah Soal Esai |
  |---|---|---|
  | **Subbab** | 10 | 5 |
  | **Bab** | 15 | 7 |
  | **Keseluruhan Materi (Modul)** | 30 | 10 |

- **FR-24**: Untuk soal PG, sistem harus menghasilkan satu jawaban benar beserta pengecoh (distractor) yang relevan secara semantik.
- **FR-25**: Untuk soal Esai, sistem harus menghasilkan kunci jawaban ideal (answer key) untuk setiap soal yang digenerasi.
- **FR-26**: Sistem harus menyimpan representasi vektor (*embedding*) dari kunci jawaban esai menggunakan IndoBERT, khusus untuk keperluan penilaian esai.
- **FR-27**: Soal yang digenerasi harus tertaut secara eksplisit ke segmen sumbernya (Subbab tertentu, Bab tertentu, atau keseluruhan Modul) agar dapat digunakan sesuai konteks sesi belajar.

### 4.5 Modul Validasi Soal (Dosen)
- **FR-28**: Dosen dapat meninjau seluruh soal (PG maupun Esai) hasil generasi AI per segmen (Subbab/Bab/Modul) untuk mata kuliah yang diampunya sebelum dipublikasikan.
- **FR-29**: Dosen dapat mengedit/merevisi soal (termasuk opsi jawaban PG) yang ambigu, tidak relevan, atau salah.
- **FR-30**: Dosen dapat menyetujui (approve) atau menolak (reject) soal per butir.
- **FR-30B**: Dosen dapat **menghapus** butir soal (baik dari draf staging maupun yang sudah tersimpan di tabel `Questions`) yang dinilai tidak layak dipakai.
- **FR-30C**: Dosen dapat **menambahkan soal secara manual** (PG maupun Esai, lengkap dengan opsi/kunci jawaban) pada suatu segmen (Subbab/Bab/Modul), sebagai pelengkap soal hasil generasi AI.
- **FR-31**: Soal hanya dapat dipublikasikan ke mahasiswa setelah status `is_validated = true`.
- **FR-31B**: Sistem harus menyimpan seluruh butir soal hasil generasi AI ke dalam **berkas draf JSON staging fisik** (`storage/staging/questions/module_{id}_draft.json`) sebelum Dosen menyetujui (*commit/publish*) soal-soal tersebut ke tabel `Questions`.

### 4.6 Modul Pembelajaran Mahasiswa (Berbasis Segmen)
- **FR-32**: Mahasiswa hanya dapat mengakses materi dan kuis dari Mata Kuliah yang ditugaskan ke Kelas tempatnya terdaftar.
- **FR-33**: Materi yang ditampilkan pada antarmuka mahasiswa disajikan dalam **tata letak 2-kolom reader yang diperluas** (Top Navbar dengan pencarian & indikator *streak*, area artikel bacaan tengah yang diperluas dengan Pokok Konsep *Make It Stick* Callout box, format spasi 1 enter per paragraf, Immediate Recall Post-test trigger card, dan Sidebar Kanan Daftar Isi bertingkat/TOC *collapsible*).
- **FR-33B**: Halaman detail Mata Kuliah pada sisi Dosen (tempat CRUD Materi & Generate Soal, FR-53K) menggunakan **tata letak 3-kolom** yang sama secara prinsip: **sidebar kiri** (navigasi/aksi), **area konten tengah** (form/tabel CRUD Materi & Soal), dan **sidebar kanan** berupa struktur dokumen Materi dalam bentuk **accordion/collapsible menu bertingkat** (gaya platform Dicoding), dengan rincian:
  - Ikon panah chevron accordion (`chevron-down` / `chevron-right`) di kiri judul Modul dan Bab menandakan status terbuka (expanded)/tertutup.
  - Judul Modul/Bab ditampilkan lebih besar & tebal, dengan penanda status selesai (lingkaran hijau bercentang `[✓]`) di pojok kanan atas saat seluruh materi di dalamnya sudah selesai/final.
  - Garis vertikal tipis abu-abu terang di sisi kiri daftar Subbab sebagai penanda visual bahwa item tersebut merupakan anak dari Bab/Modul induk.
  - Tiap baris Subbab berisi (kiri ke kanan): ikon status (lingkaran hijau bercentang bila sudah difinalisasi/lengkap), judul Subbab (teks gelap kontras), dan label keterangan/tag status aksesibilitas materi (teks abu-abu muted).
- **FR-33C**: Setelah Dosen memicu Generate Soal (FR-20D) pada suatu segmen, sidebar kanan menampilkan **menu hasil generate soal** ("**Ujian {judul Subbab/Bab/Materi}**") pada posisi berikut di dalam struktur accordion, sesuai level segmen sumbernya:
  - **Level Subbab**: menu "Ujian {judul Subbab}" muncul tepat **di bawah judul Subbab** yang bersangkutan.
  - **Level Bab**: menu "Ujian {judul Bab}" muncul **di bawah judul Subbab terakhir** pada Bab tersebut.
  - **Level Modul/keseluruhan materi**: menu "Ujian {judul Materi/Modul}" muncul **di bawah judul Subbab terakhir dari Bab terakhir** pada Modul tersebut.
- **FR-33D (Spesifikasi Collapse Sidebar & Layout Transition)**:
  - **Sidebar Utama Kiri**: Tombol ciut/kembang (`#sidebarToggleBtn`) diletakkan di bagian paling bawah navigasi sidebar di bawah menu terakhir dengan spasi vertikal khusus (`margin-top: auto; padding-top: 40px`). Transisi lebar sidebar (260px → 72px) bersifat presisten via `localStorage`.
  - **Sidebar Kanan (Dicoding-Style)**: Pada pojok kiri atas kartu sidebar kanan terdapat tombol lingkaran gelap (`.right-sidebar-toggle-btn`). Saat diciutkan, sidebar kanan menggeser memudar secara halus (0.4s cubic-bezier grid transition) dan berubah menjadi **tab kapsul melayang di batas pinggir kanan (`right: 0`, `border-radius: 24px 0 0 24px`)** bertanda ikon Lucide List (`<i data-lucide="list"></i>`).
  - **Collapse Hierarki Bertingkat (Modul & Bab)**: Setiap header Modul DAN header Bab (`.accordion-chapter-header`) memiliki ikon chevron interaktif (`chevron-down` / `chevron-right`) untuk ciut/kembang daftar subbab secara independen dengan animasi rotasi 90 derajat GPU-accelerated.
- **FR-33E (Integrasi Modern Lucide Icons & Paragraf Spacing)**:
  - Seluruh elemen ikon antarmuka menggunakan ikon vektor modern **Lucide Icons (`lucide.dev`)** secara konsisten.
  - Setiap teks paragraf materi bacaan mahasiswa & dosen dirender dalam blok `<p>` terpisah dengan jarak spasi eksplisit (1 enter space = `margin-bottom: 1.6em`) untuk kenyamanan membaca maksimal.
- **FR-33F (Detail Baca Materi Dosen & Restrukturisasi Workspace Mata Kuliah)**:
  - Halaman Workspace Mata Kuliah Dosen (`matakuliah_detail.html`) dikembangkan dalam tampilan *full-width* tanpa sidebar kanan, khusus menampilkan **Card Modul/Materi** yang ditambahkan. Seluruh badan kartu modul bersifat 100% *clickable* (`module-card-clickable`) dengan efek *hover lift* dan *glowing accent border* yang mengarahkan langsung ke halaman **Detail Baca Materi Dosen** (`/lecturer/materi/{subchapter_id}`).
  - Tombol-tombol internal (`+ Bab`, `+ Subbab`, `Generate Soal`, `Finalisasi`, `Baca Detail Materi →`) pada kartu modul dihapus untuk menjaga kebersihan visual antarmuka.
- **FR-33G (Mode Edit Structure Bab & Subbab & Auto-Increment Subbab)**:
  - Header sidebar kanan pada Halaman Detail Baca Materi Dosen disusun dalam 2 baris (Baris 1: Tombol collapse lingkaran `>` dengan spacing 16px; Baris 2: Tombol `Edit Structure`, `+ Bab`, dan `+ Subbab`).
  - Tombol **`Edit Structure`** mengaktifkan tombol ikon edit (`<i data-lucide="edit-3"></i>`) berwarna emas di ujung kanan setiap baris Bab dan Subbab pada pohon dokumen TOC.
  - Mengklik ikon edit memicu modal pop-up berbasis HTML5 Data-Attributes (`data-chap-*`, `data-sub-*`) untuk mengedit Judul Bab (`/lecturer/chapters/update`) atau Judul/Teks/File Subbab (`/lecturer/subchapters/update`) secara instan.
  - Field input `Urutan Subbab` pada modal tambah subbab dihapus; backend menghitung urutan otomatis (`existing_count + 1`). Penomoran awalan (`{{ sub.order_number }}`) di depan judul subbab dihapus dari seluruh antarmuka agar tampilan bersih dan alami. Progress bar pada sidebar kanan Dosen dihapus untuk efisiensi ruang.
- **FR-33H (Desain Layout Flush Reader & Topbar Minimalis 60px)**:
  - Antarmuka pembacaan materi Mahasiswa (`materi.html`) dan Dosen (`materi_detail.html`) disajikan dalam **tata letak 3-kolom menempel tanpa sela (*flush attached 3-pane layout*)** antara Sidebar Kanan, Area Konten Tengah, dan Sidebar Kiri.
  - Topbar bawaan dashboard (70px) digantikan secara khusus oleh **Header Reader Minimalis (60px)** yang berisi tombol kembali (*Arrow Back*) dan nama Mata Kuliah.
  - Sidebar Kanan menempel secara presisi pada batas bawah Topbar Reader (`top: 60px`) dan membentang penuh hingga batas paling bawah layar (`height: calc(100vh - 60px)`).
- **FR-33I (Desain Minimalis List Item Sidebar Kanan)**:
  - Seluruh item list pada pohon daftar isi sidebar kanan disajikan secara minimalis dengan **hanya menampilkan teks judul item saja**, tanpa ikon tambahan (buku, kilat, trofi, medali, gembok) dan tanpa lencana/badge (*badge success, warning, info, Terkunci, Lulus*).
  - Seluruh warna background item list dihilangkan (`background: transparent;`) dan garis samping dihilangkan (`border-left: none;`). Item yang sedang aktif disajikan dengan latar belakang abu-abu transparan yang halus (`background: rgba(0, 0, 0, 0.07);`).
- **FR-34**: Sistem harus memeriksa jadwal kuis pengulangan (spaced repetition) milik mahasiswa saat login.
- **FR-35**: Jika terdapat segmen materi yang memasuki masa kritis lupa, mahasiswa wajib menyelesaikan kuis pengulangan segmen tersebut sebagai prasyarat sebelum mengakses materi baru.
- **FR-35B (Blocking Modal Daily Review Jatuh Tempo)**:
  - Apabila jadwal kuis pengulangan (*Daily Review*) mahasiswa telah memasuki tenggat (jatuh tempo/due), sistem secara otomatis menampilkan **modal penahanan (*blocking modal*)** segera setelah mahasiswa login atau mengunjungi dashboard/menu lain.
  - Mahasiswa **tidak dapat menutup modal, mengabaikan kuis, atau mengakses menu/fitur apapun** di dalam aplikasi sebelum menyelesaikan kuis *Daily Review* yang jatuh tempo tersebut.
- **FR-36**: Sistem harus menyajikan **pre-test** (berbasis soal pada level segmen yang relevan) sebelum mahasiswa membaca materi baru (priming kognitif).
- **FR-36B (Modal Prompt Pemikiran Sebelum Belajar / Longtext Priming)**:
  - Sebelum mahasiswa dapat membaca materi baru (Subbab atau Bab), sistem wajib menyajikan **modal pop-up input teks panjang (*longtext input modal*)** yang meminta mahasiswa menuliskan pandangan/pemikiran awal mereka terkait apa yang akan dipelajari dari materi tersebut.
  - Form input wajib diisi dan di-submit oleh mahasiswa sebelum teks materi dapat terbuka untuk dibaca (*unlocked*). Modal ini muncul pada setiap materi baru yang belum selesai dikerjakan.
- **FR-37**: Mahasiswa dapat membaca modul pembelajaran per Subbab setelah menyelesaikan pre-test dan memasukkan pemikiran awal.
- **FR-37B (Struktur Menu Kelas Mahasiswa: Tab Kelas & Tab Mata Kuliah)**:
  - Menu **Kelas** pada antarmuka mahasiswa dilengkapi dua tab utama: **Tab Kelas** dan **Tab Mata Kuliah**.
  - **Tab Kelas**: Menampilkan daftar rekan mahasiswa di kelas tersebut dalam bentuk card bersusun menyerupai baris tabel (bersifat *read-only* tanpa link detail).
  - **Tab Mata Kuliah**: Menampilkan daftar riwayat belajar mata kuliah tersebut di bawah tombol **"Belajar"** yang terletak sejajar dengan tombol tab. Mengklik tombol "Belajar" mengarahkan mahasiswa ke halaman pembacaan materi.
  - Materi disajikan terstruktur berurutan dari atas ke bawah: mahasiswa tidak dapat mengakses materi di bawahnya sebelum menyelesaikan materi saat ini (baca materi + lulus tes $\ge 70\%$).
- **FR-38**: Segera setelah mahasiswa menyelesaikan pembacaan satu **Subbab**, sistem harus menyajikan **post-test/immediate recall** yang digenerasi khusus dari Subbab tersebut, dengan komposisi **10 soal PG dan 5 soal Esai**.
- **FR-39**: Setelah mahasiswa menyelesaikan seluruh Subbab dalam satu **Bab**, sistem harus menyajikan tes tingkat Bab dengan komposisi **15 soal PG dan 7 soal Esai**.
- **FR-40**: Setelah mahasiswa menyelesaikan seluruh Bab dalam satu **Modul/Materi**, sistem harus menyajikan tes tingkat Modul (keseluruhan materi) dengan komposisi **30 soal PG dan 10 soal Esai**.
- **FR-40B (Prasyarat Kelulusan Minimal 70% & Pembukaan Sekuensial Materi)**:
  - Ambang batas nilai minimum kelulusan untuk setiap ujian/tes segmen (Subbab, Bab, Modul) adalah **70.0%**.
  - Sistem menerapkan **pembukaan sekuensial (*sequential unlocking*)**: Subbab dan Ujian pada tahap/segmen selanjutnya tetap dalam status **terkunci 🔒** (dengan indikator visual dan proteksi pengalihan rute server-side) hingga mahasiswa dinyatakan **LULUS (nilai $\ge 70.0\%$)** pada ujian segmen sebelumnya.
  - Apabila mahasiswa belum lulus (`< 70.0%`), sistem menyajikan opsi pengulangan ujian (*retake exam*) melalui tombol **"Ulangi Ujian Ini Sekarang 🔄"**.
- **FR-41**: Mahasiswa dapat menuliskan **refleksi mandiri** (elaborasi metakognitif) setelah menyelesaikan tiap tes tingkat Subbab/Bab/Modul.

### 4.7 Modul Penilaian Otomatis
- **FR-42**: Sistem harus menilai soal **Pilihan Ganda** secara otomatis dengan mencocokkan pilihan jawaban mahasiswa terhadap kunci jawaban benar (exact match).
- **FR-43**: Sistem harus mengubah jawaban **esai** mahasiswa menjadi vektor *semantic embedding* menggunakan IndoBERT.
- **FR-44**: Sistem harus menghitung tingkat kemiripan makna antara jawaban esai mahasiswa dan kunci jawaban menggunakan **Cosine Similarity**.
- **FR-45**: Sistem harus menentukan status benar/salah (`is_correct`) untuk jawaban esai berdasarkan ambang batas (threshold) skor kemiripan.
- **FR-46**: Sistem harus menampilkan umpan balik (feedback) hasil penilaian PG dan Esai kepada mahasiswa secara instan (real-time), termasuk skor per segmen (Subbab/Bab/Modul).

### 4.8 Modul Penjadwalan Adaptif (Spaced Repetition — SM-2) & Antarmuka Daily Review
- **FR-47**: Sistem harus menghitung ulang jadwal pengulangan (`interval`, `easiness_factor`, `repetition_count`, `next_review`) menggunakan algoritma SuperMemo 2 setiap kali mahasiswa menyelesaikan tes pada suatu segmen (Subbab/Bab/Modul).
- **FR-48**: Interval pengulangan harus bersifat personal/adaptif berdasarkan performa individu mahasiswa, dan dihitung per segmen (bukan hanya per butir soal secara terpisah dari konteks segmennya).
- **FR-49**: Sistem harus menampilkan antarmuka **Daily Review** kepada mahasiswa dengan 2 Tab utama:
  - **Tab Kuis Saat Ini**: Menampilkan daftar kuis Daily Review yang jatuh tempo (siap dikerjakan) dan daftar kuis mendatang lengkap dengan **timer hitung mundur (*countdown timer*)**.
  - **Tab Riwayat Daily Review**: Menampilkan daftar riwayat kuis Daily Review yang sudah dikerjakan dalam bentuk card bersusun rapat menyerupai baris tabel (dengan paginasi 10 entri per halaman). Mengklik card mengarahkan ke halaman Detail History Pengerjaan.

### 4.9 Modul Dashboard & Monitoring
- **FR-50**: Admin dapat melihat ringkasan jumlah Dosen, Mahasiswa, Kelas, Mata Kuliah, dan status penugasan pada dashboard-nya.
- **FR-51**: Halaman **Dashboard** Dosen menampilkan **performa retensi mahasiswa sebagai informasi utama** (paling menonjol/di posisi teratas), diikuti informasi pendukung lain (mis. ringkasan jumlah Kelas & Mata Kuliah yang diampu, Tugas yang perlu dinilai, soal AI menunggu validasi).
- **FR-51B**: Dosen dapat melihat progres belajar dan statistik retensi memori mahasiswa secara detail, per kelas yang diampunya, dengan rincian performa hingga level Bab/Subbab.
- **FR-52**: Halaman **Dashboard Mahasiswa** menampilkan **Diagram Performa Ingatan / Retensi Memori**, ringkasan jadwal Daily Review dengan timer, serta tabel riwayat pengerjaan ujian.
- **FR-52B (Riwayat Pengerjaan Ujian per Sesi & Halaman Detail History)**:
  - Riwayat hasil ujian pada Dashboard Mahasiswa disajikan **per sesi pengerjaan ujian (`TestAttempt`)**, bukan per butir soal terpisah. Tabel riwayat menampilkan: Nama Ujian/Test, Nama Mata Kuliah, Waktu Pengerjaan, Status & Nilai Akhir (lencana `LULUS (≥70)` / `TIDAK LULUS (<70)`), serta tombol aksi **"Lihat Detail History 🔍"**.
  - Mengklik tombol aksi mengarahkan mahasiswa ke halaman **Detail History Ujian (`/student/history/{attempt_id}`)**, yang menampilkan rincian evaluasi lengkap per butir soal: teks pertanyaan, jenis soal (PG/Esai), jawaban mahasiswa, kunci jawaban/penjelasan, skor kemiripan IndoBERT (esai), serta nilai per nomor.
- **FR-53**: Dashboard harus tersedia dalam versi desktop dan mobile-responsive.

### 4.9B Struktur Halaman Dosen (Dashboard, Kelas per Matkul, Tugas per Matkul)
> **Catatan revisi:** navigasi Dosen disusun secara hierarkis berdasarkan Mata Kuliah yang diampu, terdiri dari 3 menu utama sidebar (Dashboard, Kelas, dan Tugas).

- **FR-53F**: Halaman **Dashboard** Dosen sesuai FR-51.
- **FR-53G (Menu Kelas Dosen & Submenu per Mata Kuliah)**:
  - Menu sidebar **Kelas** memiliki submenu/dropdown per Mata Kuliah (`- Matkul 1`, `- Matkul n`).
  - Menampilkan daftar Kelas yang ditugaskan untuk Mata Kuliah tersebut dalam bentuk card bersusun rapat menyerupai baris tabel.
  - Mengklik salah satu card kelas mengarahkan Dosen ke **Halaman Detail Kelas** yang dilengkapi dua tab utama:
    - **Tab Kelas**: Menampilkan daftar mahasiswa di kelas tsb. Mengklik mahasiswa mengarahkan ke **Halaman Detail Profil Mahasiswa** (menampilkan history belajar & diagram performa retensi memori khusus pada mata kuliah tsb).
    - **Tab Modul**: Halaman CRUD Modul & Pembentukan Struktur Materi (Modul → Bab → Subbab).
- **FR-53J**: Halaman **Matakuliah** menampilkan daftar Mata Kuliah yang ditugaskan kepada Dosen beserta detailnya.

### 4.9C Modul Tugas & Pengumpulan Tugas (Dosen & Mahasiswa)
> **Catatan:** Modul Tugas memfasilitasi penugasan mandiri suatu segmen materi (Subbab, Bab, atau Modul) beserta tenggat waktu, berjalan terpisah dari alur materi reguler.

- **FR-54 (Menu Tugas Dosen per Mata Kuliah)**:
  - Menu sidebar **Tugas** pada sisi Dosen memiliki submenu/dropdown per Mata Kuliah (`- Matkul 1`, `- Matkul n`).
  - Menyajikan dua tab utama: **Tab Tugas Aktif** dan **Tab Tugas Selesai / Lewat**.
  - Daftar tugas disajikan dalam bentuk card bersusun menyerupai baris tabel. Mengklik card tugas memperlihatkan daftar mahasiswa yang sudah mengerjakan, nilai akhir, dan detail pekerjaannya.
- **FR-54B (Pembuatan Tugas Baru oleh Dosen)**:
  - Dosen dapat membuat tugas baru dengan menugaskan segmen materi berdiri sendiri (Subbab, Bab, atau Modul) beserta tenggat waktu pengerjaan (yang dapat diperpanjang).
  - Kriteria penyelesaian tugas oleh mahasiswa: Menyelesaikan materi dan lulus tes segmen yang ditugaskan (Tes Bab atau Tes Modul) dengan **nilai minimal 70.0%**.
- **FR-55 (Menu Tugas Mahasiswa: Tab Tugas Saat Ini & Tab Riwayat)**:
  - Antarmuka **Tugas Mahasiswa** disajikan dalam 2 Tab utama: **Tab Tugas Saat Ini (Aktif)** dan **Tab Riwayat Tugas**.
  - **Tab Tugas Saat Ini**: Menampilkan card tugas yang sedang aktif. Mengklik card langsung mengarahkan mahasiswa ke segmen materi/ujian yang ditugaskan.
  - **Tab Riwayat Tugas**: Menampilkan daftar riwayat pengerjaan tugas. Mengklik card mengarahkan ke detail pengerjaan & nilai akhir.

---

## 5. Non-Functional Requirements

| ID | Kategori | Deskripsi |
|---|---|---|
| NFR-01 | Performa | Backend menggunakan arsitektur asinkron (FastAPI + Uvicorn/ASGI) agar mampu menangani pemrosesan AI (generasi soal massal via Gemini) tanpa memblokir permintaan lain. |
| NFR-01B | Efisiensi Resource | Pembentukan struktur materi (Bab/Subbab) tidak boleh melibatkan pemanggilan model AI generatif, guna menghindari biaya komputasi/API yang besar untuk materi berukuran besar (ratusan halaman); ekstraksi teks per Subbab menggunakan pustaka parsing non-AI (`python-docx`, `pdfplumber`/`PyMuPDF`). |
| NFR-02 | Reliabilitas Data | Basis data menggunakan PostgreSQL dengan dukungan MVCC untuk transaksi konkuren yang konsisten. |
| NFR-03 | Usability | Skor rata-rata *System Usability Scale* (SUS) ditargetkan ≥ 68 (ambang batas standar industri). |
| NFR-04 | Akurasi Penilaian AI | Skor penilaian otomatis (AI) untuk soal esai harus berkorelasi kuat dengan penilaian manual dosen, divalidasi melalui Spearman Rank Correlation Coefficient (target ρ mendekati 1). |
| NFR-05 | Efektivitas Intervensi | Efektivitas sistem terhadap peningkatan retensi memori diuji secara statistik melalui Randomized Controlled Trial (target *p* < 0,05). |
| NFR-06 | Kompatibilitas Platform | Antarmuka harus tersedia dan berfungsi baik pada tampilan desktop maupun mobile. |
| NFR-07 | Keamanan | Password pengguna disimpan dalam bentuk terenkripsi di database. |
| NFR-08 | Maintainability | Sistem dibangun secara modular dan adaptif sesuai metodologi RAD sehingga tiap komponen (modul/fitur) dapat diuji dan diiterasi secara independen. |
| NFR-09 | Akurasi Struktur | Struktur materi (Bab/Subbab) dibentuk manual oleh Dosen sehingga akurasinya tidak bergantung pada deteksi otomatis; Dosen tetap dapat mengedit/reorder struktur tersebut kapan pun (FR-19) untuk menjaga fleksibilitas. |
| NFR-10 | Gaya Antarmuka | Antarmuka dibangun dengan pendekatan **Multi-Page Application (MPA)**, bukan Single Page Application (SPA), dengan pola layout **dashboard bersidebar kiri** (sidebar navigasi, topbar, area konten) untuk ketiga peran pengguna (Admin, Dosen, Mahasiswa). Detail lihat `design.md` bagian 9.1. |

---

## 6. Use Case Summary

| Aktor | Use Case |
|---|---|
| Admin | Login, CRUD Akun Dosen, CRUD Akun Mahasiswa, CRUD Data Kelas, CRUD Data Mata Kuliah, CRUD Keanggotaan Mahasiswa–Kelas (Enroll/Ubah/Unenroll), CRUD Tautan Dosen–Mata Kuliah, CRUD Penugasan (Perkuliahan) Mata Kuliah–Dosen ke Kelas, Lihat Ringkasan Master Data |
| Dosen | Login, Lihat Dashboard (Retensi & Info), Lihat Daftar Kelas (card, filter per Mata Kuliah) → Detail Kelas (tabel mahasiswa + info Mata Kuliah), Lihat Daftar Mata Kuliah → Detail Mata Kuliah, Buat Modul & Bab (input judul manual), Upload File per Subbab, Edit/Reorder Struktur Bab-Subbab, Finalisasi Bab/Modul, Trigger Generate Soal PG & Esai (via AI, per segmen), Validasi/Edit/Reject Soal, Publish Soal & Materi, CRUD Tugas & Penilaian Pengumpulan Tugas, Lihat Progres & Statistik Retensi Mahasiswa |
| Mahasiswa | Login, Membaca Materi per Bab/Subbab, Mengerjakan Pre-test, Mengerjakan Post-test per Subbab, Mengerjakan Tes per Bab, Mengerjakan Tes Keseluruhan Materi, Mengerjakan Kuis Spaced Repetition, Mengisi Refleksi Mandiri, Melihat Hasil Kuis |
| Sistem (otomatis) | Ekstraksi Teks Non-AI per Subbab, Agregasi `content_text` Bab/Modul, Generate Soal PG & Esai per Segmen (AI/Gemini), Penilaian Otomatis PG (exact match) & Esai (Cosine Similarity), Set Jadwal Pengulangan per Segmen (SM-2) |

---

## 7. Acceptance Criteria / Rencana Pengujian

Sistem dinyatakan memenuhi kebutuhan apabila lolos empat metode pengujian berikut:

1. **Black Box Testing** (*Boundary Value Analysis* & *Equivalence Partitioning*) — memvalidasi fungsionalitas tiap fitur Admin (kelola akun, kelas, mata kuliah, penugasan), Dosen (login, buat Modul/Bab, upload file per Subbab, edit/reorder struktur, finalisasi Bab/Modul, generate soal, edit soal, reject soal, validasi soal, publish), dan Mahasiswa (login, pre-test, post-test per segmen, spaced repetition) terhadap nilai batas input. Termasuk validasi akurasi ekstraksi teks non-AI dari file Subbab, serta validasi kuantitas soal yang digenerasi sesuai tabel pada FR-23 (10 PG/5 Esai per Subbab, 15 PG/7 Esai per Bab, 30 PG/10 Esai per Modul).
2. **Randomized Controlled Trial (RCT)** — membuktikan efektivitas sistem terhadap retensi memori dibanding metode konvensional (target signifikansi *p* < 0,05, *power* 80–95%).
3. **Spearman Rank Correlation Coefficient (SRCC)** — memvalidasi keselarasan penilaian AI (esai) dengan penilaian manual dosen.
4. **System Usability Scale (SUS)** — mengukur kepuasan penggunaan sistem oleh 30 responden pengguna akhir, dengan skor rata-rata ditargetkan ≥ 68.

---

## 8. Ruang Lingkup Data (Referensi ke Design Document)

Entitas data utama yang perlu didukung sistem: `Users` (role: admin/dosen/mahasiswa), `Kelas`, `Mahasiswa_Kelas` (relasi keanggotaan mahasiswa–kelas per tahun ajaran), `Mata_Kuliah`, `Perkuliahan` (entitas pusat — relasi Dosen–Mata Kuliah–Kelas), `Modules` (dibuat manual, judul saja), **`Chapters` (Bab — dibuat manual)**, **`Subchapters` (Subbab — file diunggah manual, `content_text` hasil ekstraksi non-AI)**, `Questions` (tipe: PG/Esai, tertaut ke level segmen, hasil generasi AI), `Quiz Attempts`, **`Test_Attempts` (riwayat sesi pengerjaan ujian lengkap dengan snapshot JSON detail hasil per nomor)**, `Schedules`, `Reflections`, `Tugas` & `Pengumpulan_Tugas` (modul penugasan manual, baru — lihat 4.9A). Detail struktur tabel dijelaskan pada `design.md`.

## 9. Referensi Teknologi (ringkas)
- Backend: **Python 3.12**, **FastAPI**, **Uvicorn (ASGI)**
- Database: **PostgreSQL** (dengan *fallback* SQLite Async)
- AI/NLP: **Multi-AI Provider Cascade** (Gemini, Qwen, DeepSeek, Groq) + **KeyBERT & SentenceTransformer (`paraphrase-multilingual-MiniLM-L12-v2`)** untuk generasi soal PG/Esai berjenjang; **IndoBERT fine-tuned lokal (`./models/indobert-adaptive-lms-v2`)** untuk *short answer scoring* (esai)
- Ekstraksi Teks (non-AI): **python-docx** (Docx) & **PyMuPDF/pdfplumber** (PDF) — 4-lapis deteksi PDF, filter non-materi otomatis (`is_non_material_section`), serta ekstraksi gambar inline ke `storage/uploads/images/`
- Berkas Draf Staging: **JSON Staging Files** (`storage/staging/`) sebelum disetujui Dosen ke basis data
- Algoritma penjadwalan: **SuperMemo 2 (SM-2)**
- Metrik kemiripan jawaban esai: **Cosine Similarity**
- Metodologi pengembangan: **Rapid Application Development (RAD)**