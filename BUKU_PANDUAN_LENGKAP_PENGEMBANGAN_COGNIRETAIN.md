# BUKU PANDUAN LENGKAP & REKAYASA PERANGKAT LUNAK
# COGNIRETAIN LMS — "MAKE IT STICK"
## Rancang Bangun Sistem Manajemen Pembelajaran Cerdas Berbasis Natural Language Processing (NLP) dan Teori Retensi Memori Kognitif dari Nol Hingga Produksi

---

**Studi Kasus:** Mata Kuliah Perancangan Basis Data — Program Studi Manajemen Informatika / Teknik Informatika, Politeknik Negeri Fakfak  
**Arsitektur Sistem:** Full-Stack Asynchronous Python (FastAPI + SQLAlchemy Async + PostgreSQL/SQLite + Jinja2 MPA)  
**Mesin Kecerdasan Buatan:** Multi-AI Generative Provider Cascade (Gemini, Qwen, DeepSeek, Groq, KeyBERT) + Fine-Tuned IndoBERT Short Answer Scoring + SuperMemo 2 (SM-2) Spaced Repetition Engine  
**Versi Dokumen:** 2.0 (Edisi Komprehensif Produksi)  

---

## DAFTAR ISI

- [PRAKATA & INTRODUKSI BUKU](#prakata--introduksi-buku)
- [BAB I: PENDAHULUAN & LANDASAN TEORI PEDAGOGI KOGNITIF](#bab-i-pendahuluan--landasan-teori-pedagogi-kognitif)
  - [1.1 Latar Belakang Masalah Pembelajaran di Pendidikan Tinggi](#11-latar-belakang-masalah-pembelajaran-di-pendidikan-tinggi)
  - [1.2 Sindrom Ilusi Pemahaman (Illusion of Knowing) & Kurva Lupa Ebbinghaus](#12-sindrom-ilusi-pemahaman-illusion-of-knowing--kurva-lupa-ebbinghaus)
  - [1.3 Landasan Teoretis: 5 Pilar Pedagogi "Make It Stick"](#13-landasan-teoretis-5-pilar-pedagogi-make-it-stick)
  - [1.4 Studi Kasus: Mata Kuliah Perancangan Basis Data](#14-studi-kasus-mata-kuliah-perancangan-basis-data)
  - [1.5 Tujuan, Manfaat, dan Ruang Lingkup Sistem](#15-tujuan-manfaat-dan-ruang-lingkup-sistem)
- [BAB II: METODOLOGI REKAYASA SISTEM & ARSITEKTUR](#bab-ii-metodologi-rekayasa-sistem--arsitektur)
  - [2.1 Metodologi Rekayasa Perangkat Lunak: Model Rapid Application Development (RAD)](#21-metodologi-rekayasa-perangkat-lunak-model-rapid-application-development-rad)
  - [2.2 Pemilihan Pola Arsitektur: Multi-Page Application (MPA) vs Single-Page Application (SPA)](#22-pemilihan-pola-arsitektur-multi-page-application-mpa-vs-single-page-application-spa)
  - [2.3 Arsitektur Asinkron (Asynchronous Event Loop)](#23-arsitektur-asinkron-asynchronous-event-loop)
  - [2.4 Diagram Topologi Sistem & Aliran Data Makro](#24-diagram-topologi-sistem--aliran-data-makro)
  - [2.5 Keputusan Desain Kunci: Kurasi Struktur Manual Dosen vs Otomatisasi AI](#25-keputusan-desain-kunci-kurasi-struktur-manual-dosen-vs-otomatisasi-ai)
- [BAB III: ANALISIS KEBUTUHAN & PEMODELAN SISTEM](#bab-iii-analisis-kebutuhan--pemodelan-sistem)
  - [3.1 Identifikasi Aktor Sistem](#31-identifikasi-aktor-sistem)
  - [3.2 Kebutuhan Fungsional (Functional Requirements) Lengkap](#32-kebutuhan-fungsional-functional-requirements-lengkap)
  - [3.3 Kebutuhan Non-Fungsional (Non-Functional Requirements)](#33-kebutuhan-non-fungsional-non-functional-requirements)
  - [3.4 Spesifikasi Perangkat Keras dan Perangkat Lunak Pengembangan](#34-spesifikasi-perangkat-keras-dan-perangkat-lunak-pengembangan)
  - [3.5 Pemodelan UML: Use Case Diagram & Relasi Kunci](#35-pemodelan-uml-use-case-diagram--relasi-kunci)
  - [3.6 Activity Diagram Alur Kerja Utama](#36-activity-diagram-alur-kerja-utama)
- [BAB IV: PERANCANGAN & REKAYASA BASIS DATA RELASIONAL](#bab-iv-perancangan--rekayasa-basis-data-relasional)
  - [4.1 Desain Entity Relationship Diagram (ERD)](#41-desain-entity-relationship-diagram-erd)
  - [4.2 Skema Data Relasional & Penjelasan Kolom Lengkap](#42-skema-data-relasional--penjelasan-kolom-lengkap)
  - [4.3 Skema DDL & Implementasi Deklaratif SQLAlchemy 2.0 Async](#43-skema-ddl--implementasi-deklaratif-sqlalchemy-20-async)
  - [4.4 Desain Staging Storage JSON & State Transisi Data](#44-desain-staging-storage-json--state-transisi-data)
- [BAB V: PENGEMBANGAN BACKEND & BISNIS LOGIK (FASTAPI)](#bab-v-pengembangan-backend--bisnis-logik-fastapi)
  - [5.1 Setup Struktur Direktori Proyek & Manajemen Lingkungan](#51-setup-struktur-direktori-proyek--manajemen-lingkungan)
  - [5.2 Lifecycle Application: Startup, Warmup, & Inisialisasi Database](#52-lifecycle-application-startup-warmup--inisialisasi-database)
  - [5.3 Sistem Autentikasi JWT Cookie, RBAC, dan Proteksi Anti-IDOR](#53-sistem-autentikasi-jwt-cookie-rbac-dan-proteksi-anti-idor)
  - [5.4 Implementasi Router Admin: Master Data, Relasi Perkuliahan, & Bulk Import](#54-implementasi-router-admin-master-data-relasi-perkuliahan--bulk-import)
  - [5.5 Implementasi Router Dosen: Kurasi Materi, Generasi Soal, & Manajemen Tugas](#55-implementasi-router-dosen-kurasi-materi-generasi-soal--manajemen-tugas)
  - [5.6 Implementasi Router Mahasiswa: Siklus Pembelajaran Berjenjang, Priming, & Ujian](#56-implementasi-router-mahasiswa-siklus-pembelajaran-berjenjang-priming--ujian)
- [BAB VI: EKSTRAKSI DOKUMEN & MESIN GENERATOR SOAL MULTI-AI CASCADE](#bab-vi-ekstraksi-dokumen--mesin-generator-soal-multi-ai-cascade)
  - [6.1 Pipeline Ekstraksi Dokumen Multiformat (PDF, DOCX, TXT)](#61-pipeline-ekstraksi-dokumen-multiformat-pdf-docx-txt)
  - [6.2 Filter Frontmatter Non-Materi & Ekstraksi Gambar Inline](#62-filter-frontmatter-non-materi--ekstraksi-gambar-inline)
  - [6.3 Arsitektur Multi-AI Provider Cascade 5-Tingkat](#63-arsitektur-multi-ai-provider-cascade-5-tingkat)
  - [6.4 Ekstraksi Kata Kunci & Fallback Lokal (KeyBERT + SentenceTransformer)](#64-ekstraksi-kata-kunci--fallback-lokal-keybert--sentencetransformer)
  - [6.5 Generasi Distractor Semantis & Kuota Soal Berjenjang](#65-generasi-distractor-semantis--kuota-soal-berjenjang)
- [BAB VII: PENILAIAN JAWABAN ESAI OTOMATIS (ASAG) MENGGUNAKAN INDOBERT](#bab-vii-penilaian-jawaban-esai-otomatis-asag-menggunakan-indobert)
  - [7.1 Konsep Automated Short Answer Grading (ASAG)](#71-konsep-automated-short-answer-grading-asag)
  - [7.2 Model Transformer Lokal: IndoBERT Fine-Tuned](#72-model-transformer-lokal-indobert-fine-tuned)
  - [7.3 Komputasi Cosine Similarity Antar Vektor Kontekstual](#73-komputasi-cosine-similarity-antar-vektor-kontekstual)
  - [7.4 Optimasi Eksekusi: Multithreading CPU, Thread Pool, & Warmup JIT](#74-optimasi-eksekusi-multithreading-cpu-thread-pool--warmup-jit)
  - [7.5 Fallback Fast Scorer (TF-IDF Cosine Similarity)](#75-fallback-fast-scorer-tf-idf-cosine-similarity)
- [BAB VIII: ALGORITMA SPACING & RETENSI MEMORI SUPERMEMO 2 (SM-2)](#bab-viii-algoritma-spacing--retensi-memori-supermemo-2-sm-2)
  - [8.1 Teori Kurva Lupa & Interval Pengulangan Optimal](#81-teori-kurva-lupa--interval-pengulangan-optimal)
  - [8.2 Parameter Matematis Algoritma SuperMemo 2](#82-parameter-matematis-algoritma-supermemo-2)
  - [8.3 Pemetaan Nilai Ujian Kuis ke Skala Kualitas Ingatan (Quality Score)](#83-pemetaan-nilai-ujian-kuis-ke-skala-kualitas-ingatan-quality-score)
  - [8.4 Implementasi Daily Review, Deteksi Jatuh Tempo, & Pembersihan Jadwal Orphan](#84-implementasi-daily-review-deteksi-jatuh-tempo--pembersihan-jadwal-orphan)
- [BAB IX: REKAYASA ANTARMUKA & DESAIN PENGALAMAN PENGGUNA (UI/UX)](#bab-ix-rekayasa-antarmuka--desain-pengalaman-pengguna-uiux)
  - [9.1 Filosofi Desain: Anti-Slop, Hirarki Visual, & Tipografi Modern](#91-filosofi-desain-anti-slop-hirarki-visual--tipografi-modern)
  - [9.2 Tata Letak 3-Pane Flush Reader & Topbar Minimalis 60px](#92-tata-letak-3-pane-flush-reader--topbar-minimalis-60px)
  - [9.3 Komponen Accordion Struktur Bertingkat GPU-Accelerated](#93-komponen-accordion-struktur-bertingkat-gpu-accelerated)
  - [9.4 Desain Interaksi Kognitif: Modal Priming & Blocking Daily Review](#94-desain-interaksi-kognitif-modal-priming--blocking-daily-review)
  - [9.5 Tampilan Responsif Seluler & Aksesibilitas Touch Target (44x44px)](#95-tampilan-responsif-seluler--aksesibilitas-touch-target-44x44px)
- [BAB X: PENGUJIAN PERANGKAT LUNAK & EVALUASI AKADEMIK](#bab-x-pengujian-perangkat-lunak--evaluasi-akademik)
  - [10.1 Black Box Testing (Boundary Value Analysis & Equivalence Partitioning)](#101-black-box-testing-boundary-value-analysis--equivalence-partitioning)
  - [10.2 Uji Korelasi Penilaian Esai AI vs Dosen: Spearman Rank Correlation Coefficient (SRCC)](#102-uji-korelasi-penilaian-esai-ai-vs-dosen-spearman-rank-correlation-coefficient-srcc)
  - [10.3 Pengujian Aspek Kegunaan: System Usability Scale (SUS)](#103-pengujian-aspek-kegunaan-system-usability-scale-sus)
  - [10.4 Desain Eksperimen Pedagogis: Randomized Controlled Trial (RCT) Desain PICOT](#104-desain-eksperimen-pedagogis-randomized-controlled-trial-rct-desain-picot)
- [BAB XI: PENYEBARAN PRODUKSI (DEPLOYMENT), DEVOPS, & PEMELIHARAAN VPS](#bab-xi-penyebaran-produksi-deployment-devops--pemeliharaan-vps)
  - [11.1 Topologi Server Produksi: Linux Ubuntu VPS & Nginx Reverse Proxy](#111-topologi-server-produksi-linux-ubuntu-vps--nginx-reverse-proxy)
  - [11.2 Kontainerisasi: Dockerfile Multi-Stage & Docker Compose](#112-kontainerisasi-dockerfile-multi-stage--docker-compose)
  - [11.3 Konfigurasi Layanan Bare-Metal Systemd (cogniretain.service)](#113-konfigurasi-layanan-bare-metal-systemd-cogniretainservice)
  - [11.4 Pipeline Deployment Cepat 1-Klik (PowerShell & Bash SCP/Git)](#114-pipeline-deployment-cepat-1-klik-powershell--bash-scpgit)
  - [11.5 Strategi Pencadangan Database, Log Rotation, & Troubleshooting](#115-strategi-pencadangan-database-log-rotation--troubleshooting)
- [BAB XII: PENUTUP, EVALUASI PENGEMBANGAN, & RENCANA MASA DEPAN](#bab-xii-penutup-evaluasi-pengembangan--rencana-masa-depan)
  - [12.1 Refleksi Hasil Pengembangan](#121-refleksi-hasil-pengembangan)
  - [12.2 Kelemahan dan Limitasi Sistem](#122-kelemahan-dan-limitasi-sistem)
  - [12.3 Peluang Riset & Pengembangan Berkelanjutan](#123-peluang-riset--pengembangan-berkelanjutan)
- [LAMPIRAN TEKNIS](#lampiran-teknis)
  - [Lampiran A: Panduan Instalasi Cepat (Quickstart Local Setup)](#lampiran-a-panduan-instalasi-cepat-quickstart-local-setup)
  - [Lampiran B: Spesifikasi Format Berkas CSV/Excel Registrasi Mahasiswa](#lampiran-b-spesifikasi-format-berkas-csvexcel-registrasi-mahasiswa)
  - [Lampiran C: Kamus Variabel Lingkungan (.env Configuration Matrix)](#lampiran-c-kamus-variabel-lingkungan-env-configuration-matrix)

---

## PRAKATA & INTRODUKSI BUKU

Buku ini disusun sebagai dokumentasi teknis, monograf rekayasa, sekaligus panduan komprehensif implementasi perangkat lunak untuk sistem **CogniRetain LMS — Make It Stick**. Proyek ini lahir dari keresahan nyata di ranah pendidikan tinggi vokasi dan teknik: sebagian besar Learning Management System (LMS) modern hanya berfungsi sebagai repositori dokumen pasif dan sistem administrasi presensi. Mahasiswa membaca materi atau mengunduh slide presentasi secara sepintas, merasa telah menguasai konten (*illusion of knowing*), melakukan belajar kilat semalam (*cramming*) sebelum ujian, lalu melupakan hampir 80% dari seluruh konsep teknis beberapa hari kemudian.

CogniRetain dirancang dengan mendobrak paradigma pembelajaran pasif tersebut. Dengan mengawinkan prinsip sains kognitif kelas dunia dari buku monumental *"Make It Stick: The Science of Successful Learning"* (Brown, Roediger, & McDaniel) bersama teknologi mutakhir *Natural Language Processing* (NLP) dan *Large Language Models* (LLM), sistem ini mengubah materi kuliah biasa menjadi lintasan belajar aktif yang terstruktur, menantang, dan terbukti memperpanjang retensi memori jangka panjang.

Buku ini membedah seluruh aspek pembangunan CogniRetain dari nol (*ground-up*) hingga tahap penyebaran di peladen produksi (*production deployment*). Setiap bab dirancang secara sistematis agar dapat dijadikan referensi akademik bagi tugas akhir, panduan arsitektur bagi pengembang perangkat lunak, maupun acuan pedagogis bagi dosen dan tenaga pendidik.

Selamat membaca dan merekayasa masa depan pendidikan cerdas.

---

## BAB I: PENDAHULUAN & LANDASAN TEORI PEDAGOGI KOGNITIF

### 1.1 Latar Belakang Masalah Pembelajaran di Pendidikan Tinggi
Pendidikan tinggi bidang teknologi informasi, khususnya politeknik, menuntut penguasaan teori fundamental sekaligus kemahiran praktis. Namun, evaluasi hasil belajar mahasiswa kerap menunjukkan jurang yang lebar antara nilai kelulusan kuis harian dengan retensi pengetahuan jangka panjang saat mahasiswa menempuh proyek akhir atau memasuki dunia industri.

Metode belajar tradisional yang umum digunakan mahasiswa di Indonesia didominasi oleh dua aktivitas:
1. **Rereading (Membaca Berulang-ulang):** Mahasiswa membuka kembali slide materi atau diktat kuliah berulang kali dengan harapan materi tersebut melekat di kepala.
2. **Massed Practice (Cramming):** Mahasiswa memusatkan sesi belajar hanya pada satu atau dua malam sebelum ujian tengah/akhir semester berlangsung.

Penelitian sains kognitif modern telah membuktikan secara empiris bahwa kedua metode ini merupakan cara belajar yang paling tidak efektif untuk mempertahankan memori jangka panjang.

### 1.2 Sindrom Ilusi Pemahaman (Illusion of Knowing) & Kurva Lupa Ebbinghaus
Membaca ulang materi menimbulkan fenomena psikologis yang disebut **fluency illusion** atau **illusion of knowing**. Ketika teks terasa akrab (*familiar*) di mata, otak salah menafsirkan keakraban tersebut sebagai penguasaan materi (*mastery*). Padahal, informasi tersebut hanya berada pada memori kerja (*working memory*) jangka sangat pendek dan belum tertanam ke dalam memori jangka panjang (*long-term memory*).

Hermann Ebbinghaus pada tahun 1885 merumuskan **Forgetting Curve** (Kurva Lupa). Tanpa adanya intervensi pengulangan aktif:
- Dalam 20 menit pertama, manusia melupakan 42% informasi yang baru dipelajari.
- Dalam 24 jam, sebanyak 67% informasi lenyap.
- Dalam kurun waktu 30 hari, lebih dari 80% materi hilang tanpa jejak.

```
Retensi (%)
100% |===========\
     |            \     Tanpa Review (Kurva Lupa Standar)
 60% |             \
 40% |              \--------------------------
 20% |                                         \______
  0% +-------------------------------------------------> Waktu (Hari)
      Hari 1       Hari 2       Hari 7         Hari 30
```

### 1.3 Landasan Teoretis: 5 Pilar Pedagogi "Make It Stick"
Buku *"Make It Stick: The Science of Successful Learning"* yang ditulis oleh Peter C. Brown, Henry L. Roediger III, dan Mark A. McDaniel merumuskan kembali paradigma belajar berbasis bukti empiris laboratorium psikologi kognitif. CogniRetain mengadopsi 5 pilar utama ke dalam kode sumber aplikasinya:

#### 1. Retrieval Practice (Praktik Menarik Ingatan)
Belajar bukanlah proses memasukkan informasi ke dalam otak, melainkan proses **menarik kembali informasi dari dalam memori**. Setiap kali seorang pembelajar dipaksa mengingat kembali sebuah konsep tanpa melihat catatan (misalnya menjawab kuis atau menulis penjelasan esai), jalur saraf (*neural pathway*) dari konsep tersebut dipertebal. Pada CogniRetain, setiap pembacaan subbab diakhiri dengan kuis interaktif wajib (Pilihan Ganda dan Esai) dengan ambang batas kelulusan minimal 70%.

#### 2. Spaced Repetition (Pengulangan Berjarak)
Pengulangan yang paling efektif dilakukan bukan secara terus-menerus dalam satu waktu, melainkan saat memori **sudah mulai sedikit lupa**. Proses mengingat kembali yang membutuhkan usaha mental (*desirable difficulty*) inilah yang menghentikan kurva lupa Ebbinghaus dan melipatgandakan daya tahan ingatan. CogniRetain memprogram algoritma **SuperMemo 2 (SM-2)** untuk menentukan kapan suatu materi harus diujikan kembali pada mahasiswa.

#### 3. Interleaving & Varied Practice (Latihan Berselang-seling)
Alih-alih melatih satu topik secara terus-menerus (*blocked practice*), pembelajar dihadapkan pada variasi materi lintas bab. Hal ini melatih otak melakukan diskriminasi konsep: kapan rumus A digunakan, dan kapan prinsip B yang relevan. CogniRetain mengimplementasikan variasi kuis berjenjang: Kuis Subbab (fokus mikro), Ujian Bab (integrasi subtopik), dan Ujian Modul (integrasi makro lintas konsep).

#### 4. Elaboration & Metacognitive Priming (Elaborasi & Pemikiran Awal)
Elaborasi adalah proses mengaitkan materi baru dengan materi yang telah dipahami sebelumnya, atau mengekspresikan materi dalam bahasa sendiri. Sebelum membaca materi baru, CogniRetain menyajikan modal dialog pemikiran awal (**Longtext Priming Modal**): mahasiswa diminta merumuskan apa yang sudah ia ketahui tentang topik tersebut atau apa yang ia duga akan dipelajari. Pasca-ujian, mahasiswa diminta menulis refleksi metakognitif.

#### 5. Generative Learning & Desirable Difficulties
Pembelajaran menjadi lebih kokoh ketika pembelajar menghadapi kesulitan yang diinginkan (*desirable difficulties*). Menghadapi pre-test sebelum membaca materi atau menulis esai bebas yang dinilai oleh AI mengharuskan mahasiswa menghasilkan solusi mandiri (*generative response*), bukan sekadar menebak opsi acak.

### 1.4 Studi Kasus: Mata Kuliah Perancangan Basis Data
Sebagai lokus uji coba, sistem diterapkan pada mata kuliah **Perancangan Basis Data** di Politeknik Negeri Fakfak. Mata kuliah ini memiliki karakteristik khusus:
- Membutuhkan pemahaman konseptual yang tinggi (misal: integritas referensial, definisi anomali modifikasi, sifat atomis transaksi ACID).
- Membutuhkan penerapan metodologis yang ketat (misal: normalisasi bentuk 1NF, 2NF, 3NF, hingga BCNF, serta pemodelan Entity-Relationship Diagram).
- Sering menjadi momok mahasiswa karena pergeseran dari hafalan istilah menuju logika struktural.

Karakteristik materi ini sangat ideal untuk membuktikan efektivitas kombinasi soal Pilihan Ganda (presisi konsep & distractor semantik) serta soal Esai (elaborasi alasan di balik bentuk normalisasi).

### 1.5 Tujuan, Manfaat, dan Ruang Lingkup Sistem
- **Tujuan:** Membangun platform LMS mandiri berbasis web yang menerapkan retrieval practice berjenjang, penilaian esai otomatis menggunakan model transformer lokal (IndoBERT), generasi soal otomatis multi-LLM, dan penjadwalan spaced repetition personal.
- **Manfaat:**
  - *Mahasiswa:* Menguasai materi secara mendalam, terhindar dari ilusi pemahaman, dan memiliki jadwal belajar teratur.
  - *Dosen:* Menghemat ratusan jam kerja dalam pembuatan bank soal dan pemeriksaan esai manual, serta memantau retensi memori mahasiswa secara real-time.
  - *Institusi:* Meningkatkan mutu lulusan dan efektivitas pembelajaran berbasis data (*data-driven education*).
- **Ruang Lingkup:** Sistem berfokus pada web application (desktop & mobile-friendly MPA), kurasi materi oleh dosen berstruktur Modul $\rightarrow$ Bab $\rightarrow$ Subbab, serta integrasi NLP berbahasa Indonesia.

---

## BAB II: METODOLOGI REKAYASA SISTEM & ARSITEKTUR

### 2.1 Metodologi Rekayasa Perangkat Lunak: Model Rapid Application Development (RAD)
Pengembangan CogniRetain menerapkan model **Rapid Application Development (RAD)** (pendekatan James Martin / Kendall & Kendall). Model RAD dipilih karena memadukan kecepatan siklus pembangunan dengan keterlibatan pengguna akhir yang intensif (Dosen Pengampu sebagai Subject Matter Expert dan Mahasiswa sebagai Active Learner) melalui iterasi prototipe yang cepat dan terukur.

Berbeda dari model sekuensial linier (Waterfall) yang kaku atau model formal yang membutuhkan dokumentasi panjang di awal, RAD membagi pembangunan menjadi 4 fase terstruktur yang saling berkesinambungan:

```mermaid
flowchart TD
    Phase1[Fase 1: Requirements Planning<br/>Perencanaan Syarat & Kebutuhan] --> Phase2[Fase 2: User Design<br/>Perancangan Pengguna & Prototipe Visual]
    Phase2 --> Phase3[Fase 3: Construction<br/>Konstruksi Cepat & Integrasi Komponen]
    Phase3 -->|Iterasi & Evaluasi Pengguna Langsung| Phase2
    Phase3 --> Phase4[Fase 4: Cutover<br/>Pengujian Komprehensif & Penyebaran Produksi]
```

1. **Fase 1: Requirements Planning (Perencanaan Syarat & Kebutuhan)**
   - Menyelaraskan visi antara pengembang sistem, dosen ahli mata kuliah Perancangan Basis Data, dan perwakilan mahasiswa.
   - Mengidentifikasi masalah riil dalam pembelajaran vokasi: fenomena ilusi pemahaman (*illusion of knowing*), kebiasaan belajar kilat semalam (*cramming*), dan penurunan daya ingat drastis sesuai Kurva Lupa Ebbinghaus.
   - Menetapkan ruang lingkup fungsional inti: integrasi pedagogi kognitif *Make It Stick* (Retrieval Practice berjenjang, Spaced Repetition adaptif, Priming Metakognitif) dengan pemrosesan bahasa alami (NLP).
   - Menentukan peran aktor (Admin, Dosen, Mahasiswa) dan batasan arsitektural sistem tanpa tertahan dalam penyusunan dokumen abstrak yang berkepanjangan.

2. **Fase 2: User Design (Perancangan Pengguna & Prototipe Interaktif)**
   - Dosen dan mahasiswa terlibat langsung dalam lokakarya desain antarmuka (*Joint Application Design / JAD workshop*).
   - Merancang dan memvalidasi prototipe antarmuka pengguna interaktif:
     - Prototipe hierarki materi kurasi manual oleh dosen: Modul $\rightarrow$ Bab $\rightarrow$ Subbab serta pengunggahan berkas tanpa ketergantungan AI.
     - Prototipe antarmuka pembacaan *3-Pane Flush Reader* dengan Topbar minimalis 60px dan pohon daftar isi *GPU-accelerated*.
     - Prototipe interaksi kognitif: *Longtext Priming Modal* (refleksi awal sebelum membaca) dan *Blocking Modal Daily Review* (mengunci menu lain saat kuis jatuh tempo).
     - Prototipe alur *Staging Area* bagi dosen untuk memeriksa dan mengedit draf butir soal sebelum diterbitkan ke bank soal aktif.
   - Memodelkan rancangan basis data relasional (15 tabel) dan rancangan API FastAPI asinkron untuk menopang prototipe tersebut.

3. **Fase 3: Construction (Konstruksi Cepat & Integrasi Komponen)**
   - Mengubah prototipe yang telah disetujui menjadi sistem fungsional utuh dengan memanfaatkan teknologi modern berproduktivitas tinggi:
     - **Backend & Web:** FastAPI (Python 3.12 Asynchronous), SQLAlchemy 2.0 Async ORM, Jinja2 Server-Side Rendering (MPA), dan Uvicorn ASGI Server.
     - **Ekstraksi Berkas:** Parser dokumen non-AI berkecepatan tinggi (PDF multi-lapis, DOCX, TXT) dengan pembersih frontmatter otomatis dan ekstraksi gambar inline.
     - **Kecerdasan Buatan:** Mesin *Multi-AI Provider Cascade* 5-tingkat (Gemini, Qwen2.5-7B, DeepSeek, Groq, KeyBERT lokal) untuk pembuatan soal kuis otomatis, inferensi model IndoBERT PyTorch lokal untuk *Automated Short Answer Grading* (ASAG), dan kalkulator algoritma *SuperMemo 2* (SM-2).
   - Menjalankan pengujian komponen berkelanjutan (*Continuous Component Testing*) secara simultan dengan pengkodean, serta melakukan iterasi penyesuaian cepat terhadap umpan balik dosen.

4. **Fase 4: Cutover (Peralihan Sistem, Pengujian Akhir, & Produksi)**
   - Melakukan pengujian menyeluruh sebelum sistem dirilis penuh:
     - *Black Box Testing* (Boundary Value Analysis & Equivalence Partitioning) pada seluruh formulir dan aturan gatekeeping kelulusan 70%.
     - Validasi psikometrik penilaian esai: uji korelasi peringkat *Spearman Rank Correlation Coefficient* (SRCC) antara nilai dosen pakar vs nilai AI IndoBERT.
     - Evaluasi kepuasan dan kegunaan antarmuka menggunakan instrumen *System Usability Scale* (SUS) kepada 30 responden mahasiswa.
   - Penyebaran ke peladen Cloud VPS Ubuntu (`72.62.254.28`), konfigurasi Nginx Reverse Proxy, pengaktifan layanan *Systemd* (`cogniretain.service`), dan backup database.
   - Pelatihan pengguna akhir dan peralihan penuh (*go-live*) dari sistem pembelajaran konvensional ke platform CogniRetain LMS aktif pada mata kuliah Perancangan Basis Data di Politeknik Negeri Fakfak.

### 2.2 Pemilihan Pola Arsitektur: Multi-Page Application (MPA) vs Single-Page Application (SPA)
Dalam perancangan modern, kerap muncul dorongan untuk memakai kerangka kerja SPA berbasis JavaScript berat (seperti React, Vue, atau Angular). Namun, untuk CogniRetain, diputuskan secara sadar menggunakan arsitektur **Multi-Page Application (MPA)** berbasis **FastAPI + Jinja2 Server-Side Rendering (SSR)** dengan sentuhan Vanilla JavaScript asinkron (`fetch`/AJAX).

Pertimbangan rasional di balik keputusan ini adalah:
1. **Kesesuaian dengan Struktur Hierarkis:** Domain pendidikan memiliki hierarki data yang sangat jelas (`/kelas` $\rightarrow$ `/matakuliah/{id}` $\rightarrow$ `/modul/{id}` $\rightarrow$ `/subbab/{id}`). Setiap rute URL mencerminkan unit materi yang spesifik, ramah *bookmark*, dan mempermudah pelacakan sesi pengguna.
2. **Kinerja Rendah Overhead:** Aplikasi ini ditargetkan berjalan optimal di berbagai perangkat mahasiswa, termasuk ponsel kelas pemula dengan kapasitas RAM terbatas. MPA merender HTML langsung dari server, memangkas beban parsing bundel JavaScript besar di sisi klien.
3. **Keandalan Ujian & Integritas State:** State pengerjaan kuis disimpan secara atomik pada server. Navigasi reload halaman tidak merusak konsistensi data ujian.

### 2.3 Arsitektur Asinkron (Asynchronous Event Loop)
CogniRetain dibangun di atas fondasi Python asinkron menggunakan **FastAPI** dan spesifikasi **ASGI (Asynchronous Server Gateway Interface)** via peladen **Uvicorn**.

Operasi I/O seperti kueri basis data PostgreSQL/SQLite (`asyncpg`/`aiosqlite`), pembacaan berkas fisik, dan pemanggilan API pihak ketiga (Gemini, HuggingFace) berjalan secara non-blocking di dalam *event loop*. Untuk operasi yang intensif CPU (*CPU-bound*), seperti inferensi model IndoBERT PyTorch, sistem mengisolasi eksekusi menggunakan thread pool terpisah (`asyncio.to_thread`) agar *event loop* utama tetap responsif melayani ribuan koneksi web lainnya.

### 2.4 Diagram Topologi Sistem & Aliran Data Makro

```mermaid
graph TD
    Client[Klien Web: Desktop / Ponsel] -->|HTTPS / Port 443| Nginx[Nginx Reverse Proxy & SSL Engine]
    Nginx -->|Reverse Proxy / Port 8000| Uvicorn[Uvicorn ASGI Server]
    
    subgraph Backend FastAPI
        App[FastAPI Core Application]
        Auth[Auth & RBAC Middleware: JWT Cookie]
        RouterAdmin[Admin Router]
        RouterLecturer[Lecturer Router]
        RouterStudent[Student Router]
        
        App --> Auth
        Auth --> RouterAdmin
        Auth --> RouterLecturer
        Auth --> RouterStudent
    end
    
    subgraph Data Layer
        ORM[SQLAlchemy 2.0 Async ORM]
        DB[(PostgreSQL / SQLite Storage)]
        Staging[JSON Staging Filesystem: storage/staging/]
        Uploads[Media Storage: storage/uploads/]
        ORM --> DB
    end
    
    subgraph AI & NLP Engines
        MultiAI[Multi-AI Provider Cascade Engine]
        IndoBERT[IndoBERT Local PyTorch Model: indobert-adaptive-lms-v2]
        SM2[SuperMemo 2 Scheduler Engine]
        DocExtract[Document Parser & Regex Filter Engine]
    end
    
    RouterAdmin --> ORM
    RouterLecturer --> DocExtract
    RouterLecturer --> MultiAI
    RouterLecturer --> Staging
    RouterLecturer --> ORM
    
    RouterStudent --> ORM
    RouterStudent --> IndoBERT
    RouterStudent --> SM2
```

### 2.5 Keputusan Desain Kunci: Kurasi Struktur Manual Dosen vs Otomatisasi AI
Pada tahap perancangan awal (Inception Phase), sempat diusulkan bahwa dosen cukup mengunggah satu file buku utuh (misal: 300 halaman PDF), lalu kecerdasan buatan akan membedah buku tersebut menjadi Bab dan Subbab secara otomatis.

Namun, setelah melalui evaluasi teknis dan analisis biaya komputasi, pendekatan tersebut dibatalkan dan diganti dengan **Kurasi Struktur Manual oleh Dosen**:
1. **Akurasi Akademik:** AI sering salah mengenali batas bab pada dokumen akademis Indonesia yang memiliki variasi format penomoran ekstrem (huruf kapital, angka romawi, bullet tak beraturan).
2. **Efisiensi Sumber Daya Komputasi:** Mengirimkan ratusan halaman PDF ke API LLM memakan biaya ribuan token dan menimbulkan latensi sangat tinggi (bisa mencapai 2-5 menit per upload).
3. **Kendali Penuh Kurikulum:** Dosen adalah pakar materi (*Subject Matter Expert*). Dosen menentukan secara presisi urutan Modul $\rightarrow$ Bab $\rightarrow$ Subbab. Sistem hanya menjalankan ekstraksi teks murni (non-AI) yang sangat cepat (hitungan milidetik), lalu fokus kecerdasan buatan diarahkan 100% pada **generasi butir kuis dan penilaian jawaban esai**.

---

## BAB III: ANALISIS KEBUTUHAN & PEMODELAN SISTEM

### 3.1 Identifikasi Aktor Sistem
Sistem melibatkan 4 entitas/aktor yang saling berinteraksi:
1. **Administrator (Admin):** Bertindak sebagai pengelola tata kelola induk (*governance*), bertugas mengelola akun pengguna, kelas, mata kuliah, dan menetapkan matriks penugasan pengajaran dosen ke kelas tertentu.
2. **Dosen (Lecturer):** Bertindak sebagai kurator akademik, bertugas menyusun hierarki materi (Modul, Bab, Subbab), mengunggah berkas ajar, memicu dan memvalidasi soal kuis AI, memantau retensi memori mahasiswa, serta membuat tugas bebas.
3. **Mahasiswa (Student):** Bertindak sebagai pembelajar aktif (*active learner*), menjalankan siklus belajar *Make It Stick*, mengisi refleksi priming, membaca materi pada 3-pane reader, menempuh kuis kelulusan 70%, dan menyelesaikan kuis pengulangan harian (*Daily Review*).
4. **Sistem / Scheduled Engine:** Bertindak sebagai agen latar belakang yang memproses inferensi NLP, menghitung jadwal SM-2, dan membersihkan jadwal kadaluarsa.

### 3.2 Kebutuhan Fungsional (Functional Requirements) Lengkap

| Kode FR | Modul / Aktor | Deskripsi Kebutuhan Fungsional |
|---|---|---|
| **FR-01** | Autentikasi | Sistem harus mampu mengautentikasi pengguna berdasarkan kombinasi username dan password, lalu menerbitkan JWT token yang disimpan pada HTTP-Only Cookie. |
| **FR-02** | Autentikasi | Sistem harus menyediakan proteksi Role-Based Access Control (RBAC) ketat untuk membatasi akses endpoint Admin, Dosen, dan Mahasiswa. |
| **FR-03** | Admin - User | Admin dapat melakukan operasi CRUD penuh atas akun Dosen dan Mahasiswa (termasuk foto profil avatar). |
| **FR-04** | Admin - User | Admin dapat melihat halaman profil mendalam dosen (NIDN, daftar matkul diampu) dan mahasiswa (grafik retensi ingatan & tabel riwayat belajar). |
| **FR-05** | Admin - Kelas | Admin dapat mengelola master Kelas (tambah, edit, hapus, dan melihat daftar dalam bentuk card rapat menyerupai baris tabel). |
| **FR-06** | Admin - Kelas | Admin dapat mendaftarkan mahasiswa ke kelas secara manual maupun secara massal via impor berkas Excel / CSV dengan pembuatan username & password otomatis berbasis NIM. |
| **FR-07** | Admin - Matkul | Admin dapat mengelola master Mata Kuliah (kode, nama, SKS, semester kurikulum). |
| **FR-08** | Admin - Matriks | Admin dapat menautkan dosen, mata kuliah, dan kelas ke dalam entitas penugasan `Perkuliahan` (satu dosen dapat mengajar banyak kelas/matkul). |
| **FR-09** | Dosen - Materi | Dosen dapat membuat Modul (judul besar), membuat Bab (judul dan nomor urut), dan menambah Subbab (unggah PDF/DOCX/TXT atau ketik langsung). |
| **FR-10** | Dosen - Parser | Sistem harus mengekstrak teks materi secara non-AI, menyaring bagian non-materi (frontmatter/daftar isi), dan mengekstrak gambar inline ke penyimpanan fisik. |
| **FR-11** | Dosen - Finalisasi | Dosen dapat memfinalisasi Bab dan Modul, yang secara otomatis mengagregasi teks seluruh subbab menjadi teks Bab/Modul. |
| **FR-12** | Dosen - Soal AI | Dosen dapat memicu generasi soal Pilihan Ganda dan Esai secara berjenjang via Multi-AI Cascade (Subbab: 4 PG/1 Esai; Modul: 10 PG/5 Esai). |
| **FR-13** | Dosen - Bank Soal | Dosen dapat memvalidasi, menyunting teks, mengubah opsi, menghapus, atau menambah soal manual ke dalam bank soal resmi. |
| **FR-14** | Dosen - Tugas | Dosen dapat membuat tugas berbasis segmen materi dengan tenggat waktu pengumpulan (deadline) yang dapat diperpanjang. |
| **FR-15** | Dosen - Penilaian | Dosen dapat meninjau berkas tugas yang diunggah mahasiswa dan memberikan nilai serta catatan umpan balik (feedback) secara manual. |
| **FR-16** | Mhs - Priming | Sebelum membaca materi baru, mahasiswa WAJIB mengisi modal dialog pemikiran awal (*Longtext Priming Modal*) yang mengeksplorasi pengetahuan awalnya. |
| **FR-17** | Mhs - Reader | Mahasiswa dapat membaca materi menggunakan layout 3-Pane Flush Reader dengan Topbar Minimalis 60px dan daftar isi bertingkat (*collapsible accordion*). |
| **FR-18** | Mhs - Ujian | Mahasiswa harus menempuh kuis post-test Subbab, Ujian Bab, dan Ujian Modul dengan syarat kelulusan nilai persentase minimal 70.0%. |
| **FR-19** | Mhs - Gatekeeping | Jika nilai kuis < 70%, materi dan ujian tahap berikutnya terkunci; mahasiswa diwajibkan mengulang ujian hingga lulus (kecuali mode bypass pengujian aktif). |
| **FR-20** | Mhs - Evaluasi | Mahasiswa dapat melihat rincian evaluasi hasil ujian per butir soal pada halaman Riwayat Ujian, lengkap dengan skor kemiripan semantik IndoBERT. |
| **FR-21** | Mhs - SM-2 | Sistem harus menghitung ulang interval retensi memori mahasiswa menggunakan algoritma SM-2 setiap kali mahasiswa menyelesaikan sesi kuis. |
| **FR-22** | Mhs - Daily Review | Sistem menyajikan menu Daily Review; jika ada kuis yang telah jatuh tempo (*due*), sistem memicu **Blocking Modal** yang mengunci akses menu lain hingga kuis review diselesaikan. |
| **FR-23** | Mhs - Tugas | Mahasiswa dapat melihat daftar tugas aktif dan riwayat tugas, serta mengunggah berkas pengumpulan tugas sebelum tenggat waktu berakhir. |

### 3.3 Kebutuhan Non-Fungsional (Non-Functional Requirements)
1. **Performa & Latensi:** Halaman materi bacaan harus dimuat dalam waktu kurang dari 1.5 detik pada jaringan seluler 4G. Inferensi penilaian esai IndoBERT tidak boleh memblokir kueri HTTP pengguna lain.
2. **Keamanan (Security):** Kata sandi di-hash menggunakan algoritma Bcrypt. Seluruh cookie sesi diamankan dengan flag `HttpOnly`, `SameSite=Lax`, dan pembatasan otorisasi IDOR (*Insecure Direct Object Reference*) untuk memastikan mahasiswa hanya dapat mengakses kelasnya sendiri.
3. **Ketersediaan (High Availability):** Sistem harus mampu pulih secara otomatis (*auto-restart*) menggunakan daemon manager Systemd saat terjadi gangguan atau kehabisan memori.
4. **Desain & Aksesibilitas:** Seluruh komponen tombol dan target sentuh interaktif pada antarmuka mobile memenuhi standar minimum ukuran $44 \times 44$ piksel.

### 3.4 Spesifikasi Perangkat Keras dan Perangkat Lunak Pengembangan

Dalam rekayasa perangkat lunak modern, khususnya pada sistem cerdas yang mengintegrasikan komputasi asinkron tingkat tinggi, inferensi model pembelajaran mendalam (*Deep Learning Transformer*), dan interaksi *multi-provider* kecerdasan buatan, penentuan spesifikasi perangkat keras (*hardware*) dan perangkat lunak (*software*) memegang peranan krusial. Karakteristik komputasi CogniRetain LMS menuntut lingkungan pengembangan yang mampu menangani pemuatan bobot model biner ratusan megabyte ke dalam RAM, komputasi tensor multi-thread tanpa GPU terdedikasi, pembacaan berkas ajar PDF/DOCX multi-halaman secara simultan, serta emulasi peramban web modern yang responsif.

Subbab ini menjabarkan secara rinci dan terstandardisasi seluruh spesifikasi perangkat yang digunakan selama siklus perancangan, pengkodean, pengujian lokal, hingga penyebaran ke peladen produksi.

#### 3.4.1 Spesifikasi Perangkat Keras Pengembangan (Development Hardware Environment)
Pengembangan aplikasi CogniRetain LMS diimplementasikan pada unit stasiun kerja komputasi bergerak (*workstation laptop*) dengan spesifikasi fisik riil sebagai berikut:

| Komponen Perangkat Keras | Spesifikasi Teknis Mesin Pengembang | Justifikasi & Fungsi Rekayasa dalam Proyek |
|---|---|---|
| **Model & Seri Perangkat** | **Infinix INBOOK X2 (Model: INBOOK X2 GEN11)** | Laptop ultra-portabel berbahan aluminium alloy yang stabil untuk siklus pengembangan harian dan mobilitas pengujian lapangan. |
| **Prosesor (CPU)** | **11th Gen Intel® Core™ i3-1115G4 @ 3.00 GHz**<br>• 2 Physical Cores / 4 Logical Threads<br>• Base Clock: 3.00 GHz, Max Turbo Boost: 4.10 GHz<br>• Cache: 6 MB Intel® Smart Cache<br>• Arsitektur: Tiger Lake (10 nm SuperFin, 64-bit) | Bertanggung jawab mengeksekusi *event loop* asinkron FastAPI (Uvicorn), eksekusi multi-thread PyTorch CPU untuk model IndoBERT, parsing biner dokumen PDF/DOCX via PyMuPDF/pdfplumber, serta komputasi aljabar linear Cosine Similarity matriks renggang. |
| **Memori Utama (RAM)** | **8 GB (8.192 MB) DDR4 Dual-Channel (3200 MHz)** | Mengalokasikan ~1.2 GB untuk retensi bobot model transformer IndoBERT di RAM (*in-memory model caching*), ~400 MB untuk runtime Python & pustaka ASGI, serta ~4.5 GB untuk beban peramban web Chrome/Edge saat membuka inspeksi DevTools, IDE, dan simulator layar mobile secara bersamaan. |
| **Media Penyimpanan (SSD)** | **256 GB PCIe 3.0 NVMe M.2 Solid State Drive**<br>• Model: FORESEE VP1000F256G<br>• Antarmuka: PCIe Gen3 x4 NVMe 1.3<br>• Throughput: Read up to 2.100 MB/s, Write up to 1.200 MB/s | Menjamin kecepatan baca-tulis berkas berkecepatan tinggi; memuat bobot model model deep learning ke RAM dalam waktu < 2.5 detik saat *startup application warmup*, serta menghilangkan *bottleneck* I/O pada pembacaan direktori berkas `storage/staging/` dan basis data SQLite lokal. |
| **Layar Tampilan (Display)** | **14.0 Inci Full HD IPS Display**<br>• Resolusi Asli: $1920 \times 1080$ piksel (Rasio 16:9)<br>• Color Gamut: 100% sRGB, Kecerahan: 300 nits<br>• Refresh Rate: 60 Hz, Sudut Pandang: $178^\circ$ | Digunakan untuk kalibrasi visual antarmuka *3-Pane Flush Reader*, verifikasi kontras warna teks terhadap latar belakang (memenuhi standar aksesibilitas WCAG 2.1 AA/AAA rasio $\ge 4.5:1$), serta pengujian visual tata letak responsif desktop dan split-screen. |
| **Pengolah Grafis (GPU)** | **Intel® UHD Graphics for 11th Gen Intel® Processors**<br>• Frekuensi Grafis Dinamis: Hingga 1.25 GHz<br>• Arsitektur: Intel Xe LP (Architecture-based) | Menangani akselerasi perangkat keras peramban web (*GPU Hardware Acceleration*), rendering CSS transforms/transitions 60 FPS pada akordeon TOC daftar isi, serta antarmuka visual IDE. |
| **Perangkat Masukan (Input)** | **Backlit Island-Style Chiclet Keyboard + Ultra-Responsive Precision Touchpad** | Menunjang pengetikan kode sumber, instruksi prompt AI, serta navigasi multi-gesture Windows untuk beralih antar-jendela kerja. |
| **Konektivitas Jaringan** | **Wi-Fi 5 (IEEE 802.11a/b/g/n/ac) Dual-Band (2.4 GHz & 5.0 GHz) + Bluetooth 5.1** | Menyediakan latensi jaringan rendah ($< 30\text{ ms}$) untuk pemanggilan berkesinambungan ke gateway API LLM awan (Google Gemini AI Studio, Hugging Face Hub, DeepSeek, Groq Cloud API) dan transfer data deployment SCP/SSH ke peladen VPS. |
| **Kamera & Audio** | Full HD 1080p Webcam dengan Dual Flashlight LED + Speaker Stereo Digital DTS Audio Processing | Memfasilitasi koordinasi rapat evaluasi daring (Google Meet/Zoom) bersama dosen pembimbing dan tim penelaah kurikulum. |

#### 3.4.2 Spesifikasi Perangkat Lunak Pengembangan (Development Software Environment)
Perangkat lunak yang digunakan dalam pengembangan proyek ini mencakup sistem operasi, runtime bahasa pemrograman, lingkungan pengembangan terpadu (IDE), sistem manajemen basis data, pustaka dependensi inti, hingga perkakas pengujian dan otomasi:

##### 1. Sistem Operasi & Lingkungan Shell
- **Sistem Operasi:** Microsoft Windows 11 Home Single Language 64-bit (OS Build 26200 / Versi 24H2, arsitektur x86_64). Mendukung arsitektur *multiprocessing*, *thread pool scheduling* bawaan kernel NT, dan subsistem PowerShell modern.
- **Command Line Shell:** Windows PowerShell 5.1 / PowerShell 7.4 Core dan Command Prompt (CMD), digunakan untuk menjalankan perintah otomasi perakitan proyek, eksekusi skrip migrasi database, dan *pipeline 1-klik deploy*.
- **Version Control System (VCS):** Git for Windows (v2.45+ 64-bit) dengan protokol Secure Shell (OpenSSH Native) untuk sinkronisasi kode ke repositori Git terdistribusi.

##### 2. Runtime Bahasa Pemrograman & Manajemen Paket
- **Bahasa Pemrograman Inti:** Python 3.12.6 (64-bit Edition). Versi ini dipilih karena menawarkan peningkatan efisiensi interpreter (*Specializing Adaptive Interpreter*) hingga 15-25% lebih cepat dibandingkan Python versi sebelumnya, serta integrasi tipe data asinkron yang sangat stabil.
- **Isolasi Lingkungan (Virtual Environment):** Modul bawaan `venv` (`python -m venv venv`), menjamin tidak adanya konflik dependensi antar-proyek di tingkat global sistem operasi.
- **Manajer Paket Pustaka:** `pip` (Python Package Installer versi 24.x) untuk instalasi dependensi deterministik melalui `requirements.txt`.

##### 3. Editor Kode & Integrated Development Environment (IDE)
- **Editor Utama:** **Antigravity IDE** dan **Visual Studio Code (VS Code)** versi stabil terbaru.
- **Ekstensi & Plugin Wajib:**
  1. *Pylance & Python Extension (Microsoft):* Analisis tipe statis (*Type Checking Mode: Basic*), pengenalan rute FastAPI, dan navigasi definisi kelas secara instan.
  2. *Jinja Template Language Support:* *Syntax highlighting*, auto-closing tag, dan format otomatis untuk berkas HTML berbasis template Jinja2 di direktori `app/templates/`.
  3. *SQLite Viewer / Database Client:* Pemantauan langsung tabel, baris, indeks foreign key, dan validasi data seeding pada berkas `cogniretain.db` tanpa perlu menutup IDE.
  4. *GitLens:* Melacak histori komit per baris kode (*blame notation*), membandingkan revisi (*diff visualizer*), dan mengelola cabang (*branching*).
  5. *Markdown All in One / Markdown Preview Enhanced:* Penyusunan dan peninjauan langsung buku panduan teknis serta diagram Mermaid secara real-time.

##### 4. Kerangka Kerja Backend & Matriks Dependensi Python
Seluruh pustaka pendukung dikurasi secara ketat pada berkas [requirements.txt](file:///c:/Users/INFINIX/Documents/BISMILLAH%20JADI%202.0/requirements.txt) guna memastikan kompatibilitas antar-modul:

| Kategori Pustaka | Nama Pustaka & Batas Versi | Peran Teknis & Fungsionalitas dalam Sistem CogniRetain |
|---|---|---|
| **Core Web Framework** | `fastapi >= 0.110.0` | Kerangka kerja web asinkron berkecepatan tinggi; menangani perutean HTTP, dependency injection peran (RBAC), serialisasi JSON, dan validasi masukan. |
| **ASGI Web Server** | `uvicorn[standard] >= 0.28.0` | Peladen antarmuka gateway asinkron (ASGI) berkinerja tinggi berbasis `uvloop` dan `httptools` untuk memproses ratusan koneksi per detik. |
| **Process Manager** | `gunicorn >= 21.2.0` | Manajer proses WSGI/ASGI tingkat produksi untuk mengelola multi-worker uvicorn pada peladen Linux Ubuntu VPS. |
| **Skema & Validasi Data** | `pydantic >= 2.6.0`<br>`pydantic-settings >= 2.2.0` | Validasi tipe data ketat (*strict type enforcement*) pada DTO serta pemuatan otomatis variabel lingkungan dari berkas konfigurasi `.env`. |
| **Template Engine** | `jinja2 >= 3.1.3` | Mesin *Server-Side Rendering* (SSR) arsitektur Multi-Page Application (MPA); merender data modul, bab, subbab, dan hasil kuis ke HTML dinamis. |
| **Operasi Berkas Asinkron** | `aiofiles >= 23.2.1`<br>`python-multipart >= 0.0.9` | Memproses operasi I/O berkas unggahan bahan ajar (PDF/DOCX/TXT/Gambar) secara non-blocking agar tidak menghentikan loop utama server. |
| **ORM Basis Data** | `sqlalchemy >= 2.0.28` | Mesin Object-Relational Mapping (ORM) modern generasi 2.0; mengelola 15 model relasional entitas menggunakan paradigma deklaratif `AsyncSession`. |
| **Driver Basis Data Dev** | `aiosqlite >= 0.20.0` | Driver basis data SQLite asinkron untuk lingkungan pengembangan lokal (`cogniretain.db`) tanpa memerlukan instalasi daemon database eksternal. |
| **Driver Basis Data Prod** | `asyncpg >= 0.29.0`<br>`psycopg2-binary >= 2.9.9` | Driver protokol native berkecepatan tinggi untuk menghubungkan backend ke server basis data PostgreSQL 16 di peladen VPS. |
| **Autentikasi & Kriptografi** | `python-jose[cryptography] >= 3.3.0`<br>`passlib[bcrypt] >= 1.7.4`<br>`bcrypt >= 4.0.1` | Pembangkitan dan verifikasi token JSON Web Token (JWT) berbasis algoritma HS256, serta penyandian kata sandi pengguna dengan garam kriptografis (*salt*). |
| **Komputasi Tensor Deep Learning** | `torch >= 2.2.0` (CPU-optimized) | Kerangka kerja *Deep Learning* untuk mengeksekusi inferensi feed-forward model transformer IndoBERT pada CPU menggunakan multithreading inter-op. |
| **Ekosistem Transformer NLP** | `transformers >= 4.38.0`<br>`sentence-transformers >= 2.5.0` | Memuat arsitektur IndoBERT (`indobert-adaptive-lms-v2`), melakukan tokenisasi teks Bahasa Indonesia, mengekstraksi representasi vektor lapisan tersembunyi (*hidden states*), dan *mean pooling*. |
| **Generative AI Cloud SDK** | `google-generativeai >= 0.4.0` | SDK resmi Google Cloud untuk berkomunikasi dengan model Gemini 2.0 Flash sebagai generator butir soal kuis otomatis tingkat primer (Tier 1). |
| **Ekstraksi Kata Kunci & Fallback** | `keybert`, `scikit-learn`, `scipy` | Algoritma ekstraksi konsep kata kunci ajar (Tier 5 NLP Fallback) dan komputasi TF-IDF Cosine Similarity cepat jika alokasi memori tensor penuh. |
| **Kalkulasi Vektor & Aljabar** | `numpy >= 1.26.0` | Komputasi dot product, magnitudo Euclidean L2, dan normalisasi sudut Cosine Similarity antar-vektor jawaban esai mahasiswa vs kunci jawaban dosen. |
| **Ekstraksi Dokumen PDF** | `PyMuPDF (fitz) >= 1.24.0`<br>`pdfplumber >= 0.10.3`<br>`pypdf >= 4.1.0` | Paket ekstraksi teks PDF hibrida multi-lapis (deteksi font bold, heading relative size, ekstraksi gambar inline ke format PNG/JPG, dan pembersihan noise). |
| **Ekstraksi DOCX & Excel** | `python-docx >= 1.1.0`<br>`openpyxl >= 3.1.2`, `pandas` | Penguraian berkas Microsoft Word (.docx) bahan ajar perkuliahan serta pembacaan spreadsheet Excel (.xlsx) / CSV pada fitur pendaftaran massal mahasiswa kelas. |
| **Manajemen Konfigurasi** | `python-dotenv >= 1.0.1` | Pemuatan otomatis kunci rahasia API, port server, dan URI koneksi database dari berkas terisolasi `.env`. |

##### 5. Kerangka Kerja Frontend (Zero-Build Vanilla Architecture)
Sesuai arahan arsitektur non-bloatware yang ringan bagi gawai mahasiswa:
- **Markup:** HTML5 Semantik (`<header>`, `<nav>`, `<main>`, `<article>`, `<aside>`, `<section>`, `<footer>`).
- **Styling:** Vanilla CSS3 Modern tanpa dependensi framework utilitas berat. Memanfaatkan *CSS Custom Properties* (Design Tokens), modul *CSS Grid* dan *Flexbox*, efek visual *Glassmorphism* (`backdrop-filter: blur()`), serta kurva akselerasi hardware GPU untuk transisi akordeon.
- **Script Klien:** Vanilla JavaScript (ES6+ Asynchronous) menggunakan `fetch` API, `AbortController` untuk pembatalan request berlebih, *DOM manipulation* ringan, dan *Event Listeners* modular.
- **Ikonografi Vektor:** Lucide Icons (CDN v0.344.0) untuk representasi visual tombol, status kelulusan, dan indikator navigasi.
- **Tipografi:** Google Fonts CDN (*Inter* sebagai font antarmuka sistem dan *Outfit* sebagai font display judul).

##### 6. Peramban Web Pengujian & Utilitas Profiling
- **Google Chrome (v130+ 64-bit):** Peramban utama pengujian fungsionalitas, emulasi *Device Mode* (pengujian resolusi layar iPhone SE 375px, iPad Mini 768px, Laptop 1366px, Desktop 1920px), *Lighthouse Auditing* untuk mengukur skor performa, aksesibilitas, dan SEO, serta *Network Throttling* (emulasi jaringan lambat Fast 3G dan Slow 4G).
- **Microsoft Edge (Chromium Engine):** Pengujian kesesuaian lintas peramban (*cross-browser compatibility*).
- **Postman / REST Client:** Pengujian endpoint REST API otentikasi JWT, verifikasi payload staging draf soal AI, dan simulasi penyerahan lembar ujian mahasiswa.
- **OpenSSH Client & SCP (Secure Copy Protocol):** Pengiriman berkas perubahan *hot-patching* secara langsung dari direktori lokal Windows ke direktori produksi VPS `/var/www/cogniretain`.

#### 3.4.3 Spesifikasi Lingkungan Peladen Produksi (Production Server Environment)
Aplikasi CogniRetain LMS disebarkan dan beroperasi pada lingkungan peladen awan nyata (*Cloud Production VPS*) dengan spesifikasi sebagai berikut:

| Parameter Server | Nilai Konfigurasi Produksi | Keterangan & Peran Arsitektur |
|---|---|---|
| **Tipe Infrastruktur** | **Cloud Virtual Private Server (VPS)** | Peladen virtual terisolasi berkinerja tinggi yang disewa dari penyedia *cloud infrastructure*. |
| **Alamat IP Publik** | **`72.62.254.28`** | Alamat IP statis publik untuk akses perkuliahan dosen dan mahasiswa Politeknik Negeri Fakfak. |
| **Sistem Operasi Server** | **Linux Ubuntu 22.04 / 24.04 LTS (x86_64 Server Edition)** | Sistem operasi peladen berbasis kernel Linux berstabilitas tinggi dan memiliki dukungan pembaruan jangka panjang (Long-Term Support). |
| **Kapasitas Komputasi (vCPU)** | **2 Core Virtual Processor (vCPU)** | Node komputasi berbasis prosesor awan generasi modern untuk melayani permintaan HTTP simultan dan proses scoring transformer. |
| **Kapasitas Memori (RAM)** | **2.048 MB (2 GB) RAM Fisik + 4.096 MB (4 GB) Swap File Dedicated** | Alokasi memori fisik untuk menjalankan Uvicorn worker dan Nginx, didukung *swap file* 4 GB untuk menampung lonjakan alokasi memori tensor IndoBERT saat mahasiswa mengumpulkan esai bersamaan, mencegah terminasi oleh *Linux OOM Killer*. |
| **Media Penyimpanan Server** | **40 GB High-Speed NVMe Storage** | Menyimpan sistem operasi Linux, repositori kode sumber `/var/www/cogniretain`, bobot model IndoBERT lokal (`models/`), berkas unggahan mahasiswa (`storage/submissions/`), dan basis data. |
| **Peladen Web & Reverse Proxy** | **Nginx Web Server v1.18+** | Bertindak sebagai pintu gerbang *front-facing proxy*; menangani terminasi SSL, penyajian berkas statis CSS/JS/Gambar berkecepatan tinggi dengan caching 30 hari, serta memproteksi peladen aplikasi Uvicorn di port internal `8000`. |
| **Manajer Layanan (Daemon)** | **Linux Systemd Service (`cogniretain.service`)** | Menjaga ketersediaan aplikasi 24/7; memicu *auto-restart* otomatis dalam 5 detik jika terjadi kegagalan sistem atau reboot peladen. |
| **Basis Data Produksi** | **PostgreSQL 16 / SQLite Engine Teroptimasi** | Menyimpan 15 tabel relasional dengan transaksi atomik ACID, indeks performa tinggi, dan pencadangan harian otomatis. |
| **Port Jaringan Terbuka** | **Port 22 (SSH), Port 80 (HTTP), Port 443 (HTTPS)** | Port publik yang dibuka pada firewall peladen (*UFW*); port Uvicorn (8000) dan database dikunci hanya untuk akses loopback lokal (`127.0.0.1`). |

#### 3.4.4 Spesifikasi Kebutuhan Perangkat Pengguna Akhir (Client End-User Specification)
CogniRetain LMS dibangun dengan prinsip *zero-installation client*: pengguna (Dosen dan Mahasiswa) tidak perlu memasang aplikasi atau dependensi khusus, melainkan cukup menggunakan peramban web modern yang telah terpasang pada gawai masing-masing.

##### A. Perangkat Komputer Pribadi / Laptop (Dosen & Mahasiswa)
- **Kebutuhan Minimum:**
  - Prosesor: Intel Celeron / AMD A-Series Dual-Core 1.6 GHz ke atas.
  - Memori (RAM): 2 GB RAM.
  - Layar: Resolusi monitor minimum $1280 \times 720$ piksel.
  - Peramban Web: Google Chrome versi 88+, Mozilla Firefox 85+, Microsoft Edge 88+, atau Safari 14+.
  - Konektivitas Jaringan: Akses internet stabil dengan kecepatan unduh minimal 512 kbps.
- **Kebutuhan Rekomendasi:**
  - Prosesor: Intel Core i3 / AMD Ryzen 3 Quad-Core 2.0 GHz ke atas.
  - Memori (RAM): 4 GB atau 8 GB RAM.
  - Layar: Resolusi Full HD $1920 \times 1080$ piksel (optimal untuk kenyamanan membaca pada *3-Pane Flush Reader*).
  - Peramban Web: Google Chrome atau Microsoft Edge versi terbaru dengan akselerasi perangkat keras aktif.
  - Konektivitas Jaringan: Jaringan Wi-Fi broadband atau 4G/5G dengan kecepatan $\ge 5\text{ Mbps}$.

##### B. Perangkat Gawai Bergerak / Smartphone (Mahasiswa)
- **Kebutuhan Minimum:**
  - Sistem Operasi: Android 8.0 (Oreo) atau iOS 13 ke atas.
  - Memori (RAM): 1.5 GB RAM.
  - Layar: Layar sentuh kapasitif 5.0 inci dengan resolusi HD ($1280 \times 720$ piksel).
  - Peramban Web Mobile: Google Chrome Mobile, Samsung Internet Browser, atau Apple Safari Mobile.
  - Konektivitas: Jaringan seluler 3G / HSPA+ stabil.
- **Kebutuhan Rekomendasi:**
  - Sistem Operasi: Android 11+ atau iOS 16+.
  - Memori (RAM): 3 GB atau 4 GB RAM ke atas.
  - Layar: Layar sentuh Full HD+ ($2340 \times 1080$ piksel) dengan refresh rate 60 Hz atau 90 Hz.
  - Peramban Web Mobile: Chrome Mobile atau Safari Mobile versi terbaru.
  - Antarmuka Sentuh: Memenuhi standar target sentuh minimum $44 \times 44$ piksel pada seluruh radio button kuis dan navigasi drawer.
  - Konektivitas: Jaringan seluler 4G LTE atau Wi-Fi berkecepatan $\ge 2\text{ Mbps}$.

#### 3.4.5 Tabel Matriks Komparasi Kebutuhan Sistem (Minimum vs Rekomendasi)
Tabel di bawah ini merangkum komparasi spesifikasi untuk seluruh aspek ekosistem CogniRetain LMS:

| Lingkungan / Entitas | Komponen Kritis | Spesifikasi Minimum | Spesifikasi Rekomendasi (Lingkungan Riil Proyek) |
|---|---|---|---|
| **Mesin Pengembang (Dev PC)** | Prosesor (CPU) | Dual-Core 2.0 GHz (Intel Core i3 / AMD Ryzen 3) | **Intel® Core™ i3-1115G4 (11th Gen, 2C/4T up to 4.10 GHz)** |
| | Memori (RAM) | 4 GB DDR4 | **8 GB DDR4 Dual-Channel (3200 MHz)** |
| | Media Penyimpanan | 120 GB SATA SSD | **256 GB PCIe NVMe M.2 SSD (Foresee VP1000F256G)** |
| | Sistem Operasi | Windows 10 64-bit / Ubuntu 20.04 LTS | **Microsoft Windows 11 Home Single Language 64-bit (24H2)** |
| | Runtime Python | Python 3.10.x | **Python 3.12.6 (64-bit) via Virtual Environment (`venv`)** |
| | Integrated Dev Tool | VS Code dasar dengan ekstensi Python | **Antigravity IDE / VS Code + Pylance + SQLite Viewer + GitLens** |
| **Peladen Produksi (VPS)** | Arsitektur Server | 1 vCPU Cloud Server | **2 vCPU High-Performance Cloud Node** |
| | Alokasi RAM | 1 GB RAM Fisik + 2 GB Swap | **2 GB RAM Fisik + 4 GB Dedicated Linux Swap File** |
| | Media Penyimpanan | 20 GB Cloud Disk | **40 GB High-Speed NVMe Storage** |
| | Sistem Operasi Server | Linux Ubuntu 20.04 LTS | **Linux Ubuntu 22.04 / 24.04 LTS Server 64-bit** |
| | Web Server / Proxy | Nginx v1.14+ | **Nginx v1.18+ (Reverse Proxy, Gzip, Caching 30 Hari)** |
| | Daemon Manager | Crontab / Nohup script | **Linux Systemd Service (`cogniretain.service`) dengan Auto-Restart** |
| **Pengguna Dosen (PC/Laptop)** | Prosesor & RAM | Dual-Core 1.5 GHz, 2 GB RAM | Quad-Core 2.0 GHz+, 4 GB / 8 GB RAM |
| | Peramban Web | Chrome 88+ / Edge 88+ | Chrome / Edge versi terbaru (Resolusi $1920 \times 1080$) |
| **Pengguna Mahasiswa (Mobile)**| Gawai & OS | Smartphone Android 8.0 / iOS 13, RAM 1.5 GB | Smartphone Android 11+ / iOS 16+, RAM 3 GB+, 4G LTE / Wi-Fi |
| | Peramban Seluler | Chrome Mobile / Safari Mobile | Chrome Mobile / Safari Mobile (Touch Target $44 \times 44\text{ px}$) |

---

### 3.5 Pemodelan UML: Use Case Diagram & Relasi Kunci

```mermaid
flowchart LR
    subgraph Aktor
        Admin((Administrator))
        Lecturer((Dosen))
        Student((Mahasiswa))
    end

    subgraph Sistem CogniRetain
        UC1[Kelola Master Data & User]
        UC2[Tautkan Perkuliahan: Dosen-Matkul-Kelas]
        UC3[Kurasi Struktur: Modul, Bab, Subbab]
        UC4[Generasi Soal AI Berjenjang]
        UC5[Validasi & Manajemen Bank Soal]
        UC6[Kelola Tugas & Nilai Manual]
        UC7[Isi Modal Priming Metakognitif]
        UC8[Baca Materi 3-Pane Reader]
        UC9[Kerjakan Kuis: PG & Esai IndoBERT]
        UC10[Kerjakan Kuis Daily Review SM-2]
        UC11[Unggah Berkas Tugas]
    end

    Admin --> UC1
    Admin --> UC2

    Lecturer --> UC3
    Lecturer --> UC4
    Lecturer --> UC5
    Lecturer --> UC6

    Student --> UC7
    Student --> UC8
    Student --> UC9
    Student --> UC10
    Student --> UC11

    UC4 -.->|«extend»| UC5
    UC8 -.->|«precondition»| UC7
    UC9 -.->|«trigger»| UC10
```

### 3.6 Activity Diagram Alur Kerja Utama

#### Alur Sesi Belajar & Retensi Mahasiswa:
```mermaid
sequenceDiagram
    autonumber
    actor M as Mahasiswa
    participant S as Server (FastAPI)
    participant DB as Basis Data
    participant NLP as IndoBERT / TF-IDF
    participant SM2 as Engine SM-2

    M->>S: Akses Dashboard / Halaman Belajar
    S->>DB: Periksa Kuis Daily Review yang Jatuh Tempo
    alt Ada Kuis Jatuh Tempo (Due)
        S-->>M: Tampilkan BLOCKING MODAL Daily Review (Akses Lain Terkunci)
        M->>S: Kerjakan & Submit Kuis Daily Review
        S->>NLP: Evaluasi Jawaban Esai
        S->>SM2: Hitung Interval Baru
        S->>DB: Perbarui Status Jadwal
        S-->>M: Modal Tertutup, Dashboard Terbuka
    end

    M->>S: Klik Materi Subbab Baru
    S-->>M: Tampilkan MODAL PRIMING (Input Pemikiran Awal Wajib)
    M->>S: Kirim Catatan Priming Metakognitif
    S->>DB: Simpan Catatan Priming
    S-->>M: Buka Halaman 3-Pane Reader Materi

    M->>S: Selesai Membaca -> Klik Mulai Ujian Subbab
    S-->>M: Sajikan Soal (Pilihan Ganda & Esai)
    M->>S: Kirim Lembar Jawaban Ujian
    S->>NLP: Hitung Cosine Similarity Esai vs Kunci Jawaban
    S->>S: Kalkulasi Nilai Total Persentase
    S->>DB: Catat TestAttempt (Snapshot JSON)
    
    alt Nilai >= 70.0% (LULUS)
        S->>SM2: Inisialisasi Jadwal Review SM-2 (Quality 4-5)
        S->>DB: Buka Gembok Subbab Berikutnya
        S-->>M: Status LULUS: Tampilkan Hasil & Rekomendasi Maju
    else Nilai < 70.0% (TIDAK LULUS)
        S->>SM2: Set Jadwal Review Interval 1 Hari (Quality 0-2)
        S-->>M: Status TIDAK LULUS: Tombol "Ulangi Ujian Ini Sekarang"
    end
```

---

## BAB IV: PERANCANGAN & REKAYASA BASIS DATA RELASIONAL

### 4.1 Desain Entity Relationship Diagram (ERD)

```mermaid
erDiagram
    USERS ||--o{ MAHASISWA_KELAS : memiliki
    USERS ||--o{ PERKULIAHAN : mengajar
    USERS ||--o{ QUIZ_ATTEMPTS : menjawab
    USERS ||--o{ TEST_ATTEMPTS : menyelesaikan
    USERS ||--o{ SCHEDULES : dijadwalkan
    USERS ||--o{ REFLECTIONS : menulis
    USERS ||--o{ PENGUMPULAN_TUGAS : mengumpulkan

    KELAS ||--o{ MAHASISWA_KELAS : menampung
    KELAS ||--o{ PERKULIAHAN : menerima

    MATA_KULIAH ||--o{ PERKULIAHAN : dikontrak

    PERKULIAHAN ||--o{ MODULES : mencakup
    PERKULIAHAN ||--o{ TUGAS : memberikan

    MODULES ||--o{ CHAPTERS : memiliki
    MODULES ||--o{ QUESTIONS : mengaitkan

    CHAPTERS ||--o{ SUBCHAPTERS : membagi
    CHAPTERS ||--o{ QUESTIONS : mengaitkan

    SUBCHAPTERS ||--o{ QUESTIONS : mengaitkan

    QUESTIONS ||--o{ QUIZ_ATTEMPTS : dievaluasi

    TUGAS ||--o{ PENGUMPULAN_TUGAS : dinilai
```

### 4.2 Skema Data Relasional & Penjelasan Kolom Lengkap
Basis data terdiri dari 15 entitas relasional yang dinormalisasi hingga bentuk normal ketiga (3NF) guna menjamin integritas referensial dan mencegah anomali data:

#### 1. Tabel `users` (Manajemen Pengguna & Otoritas)
Menyimpan seluruh identitas akun sistem lintas peran.
- `id` (`VARCHAR(50)`, PK): Identitas unik primer (NIM untuk Mahasiswa, NIDN untuk Dosen, ID string untuk Admin).
- `username` (`VARCHAR(100)`, Unique, Indexed): Kredensial masuk aplikasi.
- `password` (`VARCHAR(255)`): Hash kata sandi terenkripsi (Bcrypt salt).
- `role` (`VARCHAR(20)`): Otoritas hak akses (`admin`, `dosen`, `mahasiswa`).
- `full_name` (`VARCHAR(150)`): Nama lengkap resmi beserta gelar.
- `avatar_url` (`VARCHAR(500)`, Nullable): Path berkas foto profil yang tersimpan di server.
- `tahun_masuk` (`VARCHAR(20)`, Nullable): Tahun angkatan masuk (khusus mahasiswa).
- `semester_aktif` (`INTEGER`, Default 1): Semester berjalan mahasiswa saat ini.
- `created_at` (`DATETIME`): Waktu pencatatan akun.

#### 2. Tabel `kelas` (Struktur Rombongan Belajar)
- `id` (`INTEGER`, PK, Autoincrement): ID unik kelas.
- `name` (`VARCHAR(100)`): Nama rombongan belajar (contoh: "TI-2A", "MI-1B").
- `angkatan` (`VARCHAR(20)`): Tahun angkatan kalender akademik (contoh: "2024").
- `created_by` (`VARCHAR(50)`, FK `users.id`): ID admin pembuat data kelas.
- `created_at` (`DATETIME`): Waktu pembuatan kelas.

#### 3. Tabel `mahasiswa_kelas` (Tabel Penghubung Many-to-Many Keanggotaan Kelas)
Memisahkan relasi mahasiswa dengan kelas agar seorang mahasiswa dapat memiliki riwayat kelas per tahun ajaran yang berbeda.
- `id` (`INTEGER`, PK, Autoincrement): ID relasi.
- `mahasiswa_id` (`VARCHAR(50)`, FK `users.id`, OnDelete CASCADE): Mahasiswa terdaftar.
- `kelas_id` (`INTEGER`, FK `kelas.id`, OnDelete CASCADE): Kelas tempat bernaung.
- `tahun_ajaran` (`VARCHAR(20)`): Tahun akademik (contoh: "2025/2026").

#### 4. Tabel `mata_kuliah` (Katalog Kurikulum)
- `id` (`INTEGER`, PK, Autoincrement): ID mata kuliah.
- `kode_mk` (`VARCHAR(30)`, Unique): Kode resmi kurikulum (contoh: "TI-301").
- `name` (`VARCHAR(150)`): Nama lengkap mata kuliah ("Perancangan Basis Data").
- `sks` (`INTEGER`, Default 3): Bobot Satuan Kredit Semester.
- `semester` (`INTEGER`, Default 1): Semester kurikulum mata kuliah diajarkan.
- `created_by` (`VARCHAR(50)`, FK `users.id`): Admin pencatat.
- `created_at` (`DATETIME`): Waktu pembuatan.

#### 5. Tabel `perkuliahan` (Matriks Distribusi Pengajaran)
Entitas sentral yang menghubungkan Dosen, Mata Kuliah, dan Kelas dalam suatu semester aktif.
- `id` (`INTEGER`, PK, Autoincrement): ID perkuliahan.
- `mata_kuliah_id` (`INTEGER`, FK `mata_kuliah.id`, OnDelete CASCADE): Mata kuliah yang diajarkan.
- `lecturer_id` (`VARCHAR(50)`, FK `users.id`, OnDelete CASCADE): Dosen pengampu.
- `kelas_id` (`INTEGER`, FK `kelas.id`, OnDelete CASCADE): Kelas peserta.
- `semester_aktif` (`VARCHAR(20)`): Tipe semester berjalan ("Ganjil" / "Genap").
- `tahun_ajaran` (`VARCHAR(20)`): Tahun kalender perkuliahan (contoh: "2025/2026").
- `hari`, `jam_mulai`, `jam_selesai` (`VARCHAR`, Nullable): Jadwal temu perkuliahan.
- `assigned_by` (`VARCHAR(50)`, FK `users.id`): Admin yang menugaskan.
- `created_at` (`DATETIME`): Waktu penugasan.

#### 6. Tabel `modules` (Wadah Materi Utama / Diktat)
- `id` (`INTEGER`, PK, Autoincrement): ID modul.
- `perkuliahan_id` (`INTEGER`, FK `perkuliahan.id`, OnDelete CASCADE): Tautan perkuliahan.
- `title` (`VARCHAR(200)`): Judul besar materi (misal: "Normalisasi & Pemodelan Relasional").
- `content_text` (`TEXT`, Nullable): Agregasi gabungan teks seluruh Bab di dalamnya.
- `file_path` (`VARCHAR(500)`, Nullable): Path dokumen fisik modul (jika diunggah langsung).
- `quiz_duration_minutes` (`INTEGER`, Default 60): Durasi alokasi pengerjaan ujian modul.
- `is_finalized` (`BOOLEAN`, Default False): Penanda bahwa materi modul telah dikunci untuk digenerasikan soal.
- `is_active` (`BOOLEAN`, Default True): Status visibilitas modul bagi mahasiswa.
- `created_at` (`DATETIME`): Waktu pembuatan.

#### 7. Tabel `chapters` (Bab Materi)
- `id` (`INTEGER`, PK, Autoincrement): ID bab.
- `module_id` (`INTEGER`, FK `modules.id`, OnDelete CASCADE): Tautan modul induk.
- `order_number` (`INTEGER`, Default 1): Urutan bab di dalam modul (1, 2, 3, dst).
- `title` (`VARCHAR(200)`): Judul bab (misal: "Bentuk Normal Pertama (1NF) & Ketergantungan Fungsional").
- `content_text` (`TEXT`, Nullable): Agregasi teks gabungan seluruh subbab dalam bab terkait.
- `quiz_duration_minutes` (`INTEGER`, Default 30): Durasi pengerjaan ujian bab.
- `is_finalized` (`BOOLEAN`, Default False): Status finalisasi bab oleh dosen.
- `created_at` (`DATETIME`): Waktu pembuatan bab.

#### 8. Tabel `subchapters` (Subbab Materi & Unit Pembacaan Mahasiswa)
- `id` (`INTEGER`, PK, Autoincrement): ID subbab.
- `chapter_id` (`INTEGER`, FK `chapters.id`, OnDelete CASCADE): Tautan bab induk.
- `order_number` (`INTEGER`, Default 1): Urutan subbab di dalam bab (1.1, 1.2, dst).
- `title` (`VARCHAR(200)`): Judul spesifik subbab.
- `content_path` (`VARCHAR(500)`, Nullable): Lokasi berkas asli yang diunggah dosen.
- `content_text` (`TEXT`): Teks murni hasil ekstraksi yang dibaca mahasiswa pada 3-pane reader.
- `quiz_duration_minutes` (`INTEGER`, Default 15): Durasi ujian mikro subbab.
- `created_at` (`DATETIME`): Waktu pembuatan subbab.

#### 9. Tabel `questions` (Bank Soal Kuis AI & Manual)
- `id` (`INTEGER`, PK, Autoincrement): ID unik butir soal.
- `segment_level` (`VARCHAR(20)`): Level cakupan soal (`subchapter`, `chapter`, `module`).
- `subchapter_id`, `chapter_id`, `module_id` (`INTEGER`, FK, Nullable): Foreign key ke salah satu segmen terkait sesuai `segment_level`.
- `question_type` (`VARCHAR(20)`): Tipe butir soal (`pg` untuk Pilihan Ganda, `essay` untuk Esai).
- `question_text` (`TEXT`): Redaksi kalimat pertanyaan.
- `options` (`TEXT`, Nullable): Serialisasi JSON array daftar pilihan jawaban A, B, C, D (khusus PG).
- `correct_option` (`VARCHAR(10)`, Nullable): Huruf opsi kunci jawaban benar (khusus PG).
- `answer_key` (`TEXT`, Nullable): Kunci jawaban referensi atau penjelasan ideal (khusus Esai).
- `answer_embedding` (`TEXT`, Nullable): Serialisasi JSON vektor numerik (768 dimensi) hasil inferensi IndoBERT dari kunci jawaban esai.
- `is_validated` (`BOOLEAN`, Default False): Penanda persetujuan dosen; hanya soal yang berstatus `true` yang akan disajikan kepada mahasiswa.
- `created_at` (`DATETIME`): Waktu pembuatan soal.

#### 10. Tabel `quiz_attempts` (Log Jawaban Mahasiswa per Nomor)
- `id` (`INTEGER`, PK, Autoincrement): ID catatan jawaban.
- `student_id` (`VARCHAR(50)`, FK `users.id`, OnDelete CASCADE): Mahasiswa penjawab.
- `question_id` (`INTEGER`, FK `questions.id`, OnDelete CASCADE): Butir soal yang dijawab.
- `student_answer` (`TEXT`): Teks jawaban yang diserahkan mahasiswa.
- `similarity_score` (`FLOAT`, Nullable): Skor kemiripan Cosine Similarity (0.0 - 1.0) untuk esai.
- `is_correct` (`BOOLEAN`): Penanda kebenaran biner (exact match untuk PG, $\ge$ ambang batas untuk Esai).
- `created_at` (`DATETIME`): Waktu penyerahan jawaban.

#### 11. Tabel `test_attempts` (Rekapitulasi Sesi Ujian Lengkap)
Mencatat satu rangkaian ujian utuh sebagai rekam jejak akademik mahasiswa.
- `id` (`INTEGER`, PK, Autoincrement): ID sesi pengerjaan ujian.
- `student_id` (`VARCHAR(50)`, FK `users.id`, OnDelete CASCADE): Mahasiswa peserta ujian.
- `segment_level` (`VARCHAR(20)`): Level ujian (`subchapter`, `chapter`, `module`, `pretest`).
- `segment_ref_id` (`INTEGER`): ID referensi segmen yang diujikan.
- `title` (`VARCHAR(250)`): Nama sesi ujian (contoh: "Ujian Subbab 1.1: Konsep RDBMS").
- `course_name` (`VARCHAR(150)`, Nullable): Nama mata kuliah saat ujian diambil.
- `score_percentage` (`FLOAT`): Skor akhir persentase mahasiswa ($0.0 - 100.0\%$).
- `is_passed` (`BOOLEAN`, Default False): Status kelulusan biner (Bernilai `True` jika skor $\ge 70.0\%$).
- `correct_count` (`INTEGER`, Default 0): Jumlah butir soal yang berhasil dijawab benar.
- `total_questions` (`INTEGER`, Default 0): Total keseluruhan butir soal dalam lembar ujian.
- `details_json` (`TEXT`, Nullable): Snapshot JSON komprehensif yang membekukan butir soal, opsi, jawaban mahasiswa, kunci, dan nilai per nomor saat ujian diselesaikan.
- `created_at` (`DATETIME`): Waktu penutupan lembar ujian.

#### 12. Tabel `schedules` (Status Mesin Spaced Repetition SM-2)
- `id` (`INTEGER`, PK, Autoincrement): ID jadwal pengulangan.
- `student_id` (`VARCHAR(50)`, FK `users.id`, OnDelete CASCADE): Mahasiswa bersangkutan.
- `segment_level` (`VARCHAR(20)`): Tingkat materi yang diulang (`subchapter`, `chapter`, `module`).
- `segment_ref_id` (`INTEGER`): ID segmen materi terkait.
- `easiness_factor` (`FLOAT`, Default 2.5): Koefisien kemudahan ingatan mahasiswa ($EF \ge 1.3$).
- `interval` (`INTEGER`, Default 1): Jarak hari sebelum materi muncul kembali di Daily Review.
- `repetition_count` (`INTEGER`, Default 0): Frekuensi kelulusan pengulangan beruntun.
- `next_review` (`DATETIME`): Titik waktu tanggal saat materi jatuh tempo untuk diulang.
- `is_passed` (`BOOLEAN`, Default False): Status penguasaan retensi terakhir.

#### 13. Tabel `reflections` (Catatan Metakognitif & Priming)
- `id` (`INTEGER`, PK, Autoincrement): ID refleksi.
- `student_id` (`VARCHAR(50)`, FK `users.id`, OnDelete CASCADE): Mahasiswa penulis.
- `segment_level` (`VARCHAR(20)`): Level materi terkait.
- `segment_ref_id` (`INTEGER`): ID segmen materi.
- `content` (`TEXT`): Teks narasi pemikiran mahasiswa.
- `is_initial_priming` (`BOOLEAN`, Default False): Bernilai `True` jika merupakan pemikiran awal sebelum membaca, dan `False` jika merupakan refleksi elaborasi pasca-ujian.
- `created_at` (`DATETIME`): Waktu pencatatan.

#### 14. Tabel `tugas` & 15. Tabel `pengumpulan_tugas` (Modul Tugas Standalone)
Mengakomodasi penugasan bebas dari dosen di luar kuis otomatis AI. Menyimpan judul, deskripsi instruksi, deadline, berkas lampiran jawaban mahasiswa (`file_path`), waktu kumpul, serta nilai dan umpan balik teks manual dari dosen.

### 4.3 Skema DDL & Implementasi Deklaratif SQLAlchemy 2.0 Async
Diimplementasikan menggunakan kelas `Mapped` dan `mapped_column` pada file `app/models.py`. Kueri asinkron dioperasikan menggunakan engine `create_async_engine`:

```python
# app/database.py (Cuplikan Konfigurasi Engine Asinkron)
import os
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from sqlalchemy.orm import declarative_base

DATABASE_URL = os.getenv("DATABASE_URL", "sqlite+aiosqlite:///./cogniretain.db")

# Jika menggunakan PostgreSQL di produksi, ubah prefix postgres:// ke postgresql+asyncpg://
if DATABASE_URL.startswith("postgresql://"):
    DATABASE_URL = DATABASE_URL.replace("postgresql://", "postgresql+asyncpg://", 1)

engine = create_async_engine(
    DATABASE_URL,
    echo=False,
    pool_pre_ping=True,
    future=True
)

AsyncSessionLocal = async_sessionmaker(
    bind=engine,
    class_=AsyncSession,
    expire_on_commit=False,
    autoflush=False
)

Base = declarative_base()

async def get_db():
    async with AsyncSessionLocal() as session:
        try:
            yield session
        finally:
            await session.close()
```

### 4.4 Desain Staging Storage JSON & State Transisi Data
Ketika dosen memicu fitur generasi soal AI pada suatu segmen materi, butir-butir soal hasil keluaran LLM **tidak langsung disuntikkan ke dalam tabel `questions`**. Hal ini dilakukan untuk mencegah pencemaran basis data oleh soal yang tidak akurat (*AI hallucination*) atau duplikatif.

Sistem menerapkan pola **Staging Buffer** berbasis berkas JSON pada direktori fisik:
`storage/staging/questions/{segment_level}_{segment_id}_draft.json`

Struktur berkas draf staging:
```json
{
  "segment_level": "subchapter",
  "segment_id": 42,
  "generated_at": "2026-09-21T10:30:00Z",
  "provider_used": "Gemini-2.0-Flash",
  "questions": [
    {
      "temp_id": 1,
      "question_type": "pg",
      "question_text": "Apa fungsi utama dari proses normalisasi 1NF?",
      "options": ["A. Menghilangkan ketergantungan transitif", "B. Menghilangkan grup berulang", "C. Menghubungkan foreign key", "D. Mengenkripsi tabel"],
      "correct_option": "B",
      "explanation": "1NF mewajibkan setiap atribut bernilai atomik dan tidak ada kelompok berulang."
    },
    {
      "temp_id": 2,
      "question_type": "essay",
      "question_text": "Jelaskan mengapa anomali penyisipan dapat merugikan integritas basis data!",
      "answer_key": "Anomali penyisipan menyebabkan data tidak dapat dicatat tanpa keberadaan atribut lain yang belum diketahui...",
      "explanation": "Ekstraksi konsep dari subbab integritas data."
    }
  ]
}
```
Dosen membuka antarmuka validasi (`/lecturer/staging/...`), meninjau setiap butir, mengoreksi teks jika diperlukan, menghapus butir cacat, lalu menekan tombol **"Setujui & Publikasikan ke Bank Soal"**. Pada titik ini, sistem membaca berkas JSON tersebut, menghitung vektor embedding IndoBERT untuk setiap soal esai, lalu memindahkannya secara atomik ke tabel relasional `questions` dengan flag `is_validated = True`.

---

## BAB V: PENGEMBANGAN BACKEND & BISNIS LOGIK (FASTAPI)

### 5.1 Setup Struktur Direktori Proyek & Manajemen Lingkungan
Proyek CogniRetain dirancang dengan struktur modular yang bersih, memisahkan lapisan rute, model data, logika bisnis (services), template tampilan, dan aset statis:

```
BISMILLAH JADI 2.0/
├── app/
│   ├── routers/             # Rute HTTP per peran
│   │   ├── auth_router.py   # Login, Logout, Cookie Handling
│   │   ├── admin_router.py  # Master Data, User CRUD, Matriks Perkuliahan
│   │   ├── lecturer_router.py # Kurasi Materi, Generator Soal, Tugas
│   │   └── student_router.py  # Reader, Sesi Ujian, Daily Review
│   ├── services/            # Logika Bisnis & Mesin AI
│   │   ├── extractor.py     # Ekstraksi PDF, DOCX, TXT, dan gambar
│   │   ├── multi_ai_generator.py # Cascade Engine (Gemini, Qwen, DeepSeek, Groq)
│   │   ├── question_generation.py # Fallback Lokal KeyBERT
│   │   ├── essay_scorer.py  # IndoBERT PyTorch & Cosine Similarity
│   │   ├── sm2_scheduler.py # Algoritma Spaced Repetition SM-2
│   │   └── timezone.py      # Pengaturan Waktu Lokal (WIP/WIT/WITA)
│   ├── templates/           # Jinja2 HTML Templates
│   │   ├── admin/           # Dashboard & CRUD Admin
│   │   ├── lecturer/        # Antarmuka Kurator Dosen
│   │   ├── student/         # Reader, Kuis, & History Mahasiswa
│   │   └── base.html        # Shell Layout Utama & Script
│   ├── static/              # CSS, JavaScript, Logo, & Favicon
│   ├── auth.py              # Otentikasi JWT & Dependency Injection Role
│   ├── database.py          # SQLAlchemy Engine & Session Generator
│   ├── models.py            # Deklarasi Model 15 Tabel Basis Data
│   └── seed.py              # Inisialisasi Akun Superadmin & Data Default
├── models/
│   └── indobert-adaptive-lms-v2/ # Bobot Model IndoBERT Lokal
├── storage/
│   ├── staging/             # Draf JSON Soal AI
│   ├── uploads/             # Berkas Avatar & Gambar Inline
│   └── submissions/         # Berkas Tugas Mahasiswa
├── Dockerfile               # Kontainer Produksi
├── docker-compose.yml       # Orkestrasi Servis
├── main.py                  # Entry Point Utama Aplikasi
└── requirements.txt         # Daftar Dependensi Pustaka Python
```

### 5.2 Lifecycle Application: Startup, Warmup, & Inisialisasi Database
Pada file `main.py`, siklus hidup aplikasi dikelola menggunakan manajer konteks `lifespan` FastAPI. Dua proses krusial dijalankan sebelum peladen membuka porta koneksi:
1. **Inisialisasi Skema & Data Benih (`seed_data`):** Memastikan seluruh tabel terbentuk dan akun superadmin siap digunakan.
2. **Blocking JIT Warmup Model IndoBERT:** Mengimpor pustaka PyTorch dan memuat bobot model IndoBERT ke dalam memori RAM peladen, serta melakukan komputasi dummy embedding satu kali. Hal ini memastikan bahwa request pertama dari mahasiswa yang menyelesaikan ujian tidak mengalami lonjakan latensi (*cold-start penalty*).

```python
# main.py (Cuplikan Lifespan Manager)
@asynccontextmanager
async def lifespan(app: FastAPI):
    # 1. Inisialisasi DB & Seed
    try:
        await seed_data()
    except Exception as e:
        print(f"[Lifespan Init Warning] {e}")

    # 2. Pemuatan & JIT Warmup IndoBERT ke RAM
    try:
        from app.services.essay_scorer import init_embedding_model
        print("[Startup] Memuat model IndoBERT ke memori...", flush=True)
        await asyncio.to_thread(init_embedding_model)
        print("[Startup] IndoBERT model 100% siap di memori!", flush=True)
    except Exception as e:
        print(f"[Startup] Gagal memuat IndoBERT: {e}")

    yield
```

### 5.3 Sistem Autentikasi JWT Cookie, RBAC, dan Proteksi Anti-IDOR
Untuk mengeliminasi celah pencurian token via serangan *Cross-Site Scripting* (XSS), token otentikasi JWT tidak disimpan di `localStorage` peramban, melainkan disematkan ke dalam **HTTP-Only Cookie** bernama `access_token`.

Fungsi pembantu otorisasi didefinisikan secara deklaratif menggunakan dependensi FastAPI:
```python
# app/auth.py (Cuplikan Dependency RBAC)
def require_role(allowed_roles: list[str]):
    async def role_checker(
        request: Request,
        current_user: User = Depends(get_current_active_user)
    ):
        if current_user.role not in allowed_roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Akses Ditolak: Anda tidak memiliki otoritas untuk membuka modul ini."
            )
        return current_user
    return role_checker
```

Selain pemeriksaan peran, sistem menerapkan proteksi **Anti-IDOR (Insecure Direct Object Reference)** pada router mahasiswa. Ketika mahasiswa meminta akses ke materi atau kuis tertentu, sistem memverifikasi secara langsung di basis data apakah ID mahasiswa tersebut terdaftar di rombongan belajar (`MahasiswaKelas`) yang memiliki relasi resmi (`Perkuliahan`) dengan modul tersebut:
```python
# app/routers/student_router.py (Pemeriksaan Anti-IDOR)
async def verify_student_segment_access(db: AsyncSession, student_id: str, segment_level: str, segment_ref_id: int) -> bool:
    # Memastikan mahasiswa hanya dapat mengakses segmen dari perkuliahan kelasnya
    ...
```

### 5.4 Implementasi Router Admin: Master Data, Relasi Perkuliahan, & Bulk Import
File `app/routers/admin_router.py` mengelola operasi tata kelola institusi:
- **Pendaftaran Pengguna:** Mendukung pembuatan akun dosen/mahasiswa satu per satu maupun massal.
- **Bulk Import CSV / Excel:** Admin mengunggah berkas Excel (`.xlsx`) atau `.csv` berisi kolom `nama`, `nim`, `kelas`, `tahun_masuk`, dan `semester`. Sistem secara otomatis membaca berkas menggunakan pustaka Pandas/OpenPyXL, melakukan hashing kata sandi default berupa NIM mahasiswa, memasukkannya ke tabel `users`, dan menautkannya ke tabel `mahasiswa_kelas` dalam satu transaksi basis data atomik.
- **Matriks Perkuliahan:** Mengaitkan dosen pengampu dengan kelas dan mata kuliah yang diajarkan, membentuk baris di tabel `perkuliahan`.

### 5.5 Implementasi Router Dosen: Kurasi Materi, Generasi Soal, & Manajemen Tugas
File `app/routers/lecturer_router.py` menyediakan alur kerja terstruktur bagi dosen:
1. Menampilkan ringkasan metrik retensi mahasiswa per kelas yang diampu pada Dashboard Dosen.
2. Menyediakan antarmuka penambahan modul materi:
   - Dosen memasukkan judul Modul.
   - Dosen menambahkan Bab dengan urutan logis.
   - Dosen menambahkan Subbab dengan mengunggah berkas ajar atau mengetik teks langsung.
3. Menjalankan pipeline ekstraksi teks non-AI dan membersihkan frontmatter.
4. Menyediakan tombol pemicu generasi soal AI berjenjang yang memanggil modul `multi_ai_generator.py`.
5. Menyediakan antarmuka peninjauan draf soal di staging area sebelum dipublikasikan permanen.
6. Menyediakan antarmuka CRUD tugas kuliah manual beserta pemeriksaan lembar kerja mahasiswa.

### 5.6 Implementasi Router Mahasiswa: Siklus Pembelajaran Berjenjang, Priming, & Ujian
File `app/routers/student_router.py` mengatur perjalanan belajar mahasiswa:
1. **Intersepsi Daily Review:** Pada setiap pemanggilan rute dashboard, sistem memeriksa apakah ada kuis SM-2 yang jatuh tempo. Jika ada, mahasiswa dialihkan atau disuguhi modal interaktif yang memblokir akses fitur lain hingga kuis review diselesaikan.
2. **Longtext Priming:** Mahasiswa yang pertama kali membuka subbab materi diharuskan mengisi refleksi awal melalui formulir modal dialog. Jawaban disimpan di tabel `reflections` dengan flag `is_initial_priming = True`.
3. **Penyajian 3-Pane Reader:** Materi ditampilkan dalam antarmuka pembacaan bersih tanpa distraksi.
4. **Pengerjaan Lembar Ujian:** Mahasiswa menjawab butir kuis. Saat formulir dikirimkan:
   - Soal PG dinilai menggunakan *exact match*.
   - Soal Esai dinilai melalui komputasi Cosine Similarity model IndoBERT lokal.
   - Nilai akhir persentase dihitung: $\text{Skor} = \frac{\text{Benar}}{\text{Total}} \times 100\%$.
   - Snapshot lengkap pengerjaan disimpan ke kolom `details_json` tabel `test_attempts`.
   - Jika skor $\ge 70.0\%$, kunci subbab berikutnya dibuka dan jadwal SM-2 diperbarui dengan kualitas ingatan tinggi ($q = 4$ atau $5$).
   - Jika skor $< 70.0\%$, materi berikutnya tetap terkunci dan mahasiswa diberikan opsi mengulang lembar ujian.

---

## BAB VI: EKSTRAKSI DOKUMEN & MESIN GENERATOR SOAL MULTI-AI CASCADE

### 6.1 Pipeline Ekstraksi Dokumen Multiformat (PDF, DOCX, TXT)
Sistem CogniRetain dirancang untuk memproses berkas bahan ajar perkuliahan secara mandiri tanpa ketergantungan pada layanan cloud pihak ketiga. Pada berkas **DOCX**, sistem menggunakan `python-docx` untuk menyusuri paragraf dan tabel. Pada berkas **TXT**, sistem membaca *stream* UTF-8 murni.

Khusus untuk dokumen **PDF**, yang sering kali memiliki struktur biner rumit dan tata letak tidak beraturan, sistem menerapkan strategi deteksi berjenjang 4-lapis:
1. **Lapis 1: PDF Document Outline / Bookmark:** Memeriksa struktur TOC internal dokumen menggunakan `pdfplumber` / `PyMuPDF`.
2. **Lapis 2: Hybrid Gaya Font Bold + Pola Regex:** Mendeteksi judul subbab berdasarkan ketebalan teks (*bold font flags*) yang dikombinasikan dengan pola regex judul akademik Indonesia (misal: `^[A-Z0-9\.\s]{3,80}$`). Ini adalah metode paling akurat untuk diktat dosen.
3. **Lapis 3: Heuristik Ukuran Font:** Membandingkan ukuran font teks (*font size*) relatif terhadap ukuran font rata-rata badan paragraf (*body text*). Teks dengan ukuran lebih besar dari $1.2 \times$ rata-rata dikategorikan sebagai *heading*.
4. **Lapis 4: Fallback Pola Teks Regex:** Jika seluruh metadata PDF di atas dihilangkan (*flattened*), sistem mencari pola penomoran klasik (misal: "A. Definisi", "1.1 Latar Belakang").

```python
# app/services/extractor.py (Cuplikan Konsep Normalisasi Teks)
def clean_extracted_text(text: str) -> str:
    # Menggabungkan baris terputus akibat wrap PDF tanpa merusak list & paragraf
    lines = text.splitlines()
    cleaned_lines = []
    for line in lines:
        stripped = line.strip()
        if not stripped:
            cleaned_lines.append("")
            continue
        cleaned_lines.append(stripped)
    return "\n".join(cleaned_lines)
```

### 6.2 Filter Frontmatter Non-Materi & Ekstraksi Gambar Inline
Masalah umum dalam ekstraksi dokumen akademik adalah tercampurnya halaman pendahuluan (seperti kata pengantar, lembar pengesahan, daftar pustaka) ke dalam materi ajar.

CogniRetain menyematkan modul **Frontmatter Filter Engine** yang mencocokkan setiap potongan teks terhadap kumpulan pola regex `NON_MATERIAL_PATTERNS`:
- Hak Cipta & Sanksi Pelanggaran (Copyright)
- Kata Pengantar & Prakata
- Lembar Pengesahan & Daftar Penyusun
- Daftar Isi, Daftar Tabel, Daftar Gambar
- Glosarium & Indeks
- Daftar Pustaka & Bibliografi

Potongan teks yang cocok dengan pola di atas secara otomatis diafkir agar tidak dijadikan bahan bacaan maupun sumber kuis AI.

Selain teks, gambar teknis (diagram ERD, skema relasi, tabel arsitektur) yang tersemat di dalam berkas PDF/DOCX diekstraksi secara biner, disimpan ke direktori peladen `storage/uploads/images/` dengan nama unik berbasis hash SHA-256, lalu disisipkan kembali ke dalam `content_text` sebagai tag HTML:
`<img src="/storage/uploads/images/{hash}.png" class="reader-embedded-img" alt="Ilustrasi Materi">`
Hal ini memastikan mahasiswa tetap dapat melihat bagan visual pada 3-pane reader.

### 6.3 Arsitektur Multi-AI Provider Cascade 5-Tingkat
Ketergantungan pada satu penyedia API LLM tunggal adalah kelemahan fatal dalam sistem produksi: API dapat mengalami *rate limiting*, kehabisan kuota, *outage* peladen, atau perubahan kebijakan.

Untuk menjamin ketersediaan sistem hingga 99.9%, CogniRetain merancang arsitektur **Multi-AI Provider Cascade 5-Tingkat** (`app/services/multi_ai_generator.py`):

```mermaid
flowchart TD
    Start([Dosen Trigger Generate Soal]) --> Tier1{Tier 1: Google Gemini API}
    Tier1 -->|Sukses Valid JSON| Output[Simpan ke Draf Staging]
    Tier1 -->|Rate Limit / Error / Timeout| Tier2{Tier 2: Qwen2.5-7B via Hugging Face}
    
    Tier2 -->|Sukses Valid JSON| Output
    Tier2 -->|Gagal / Model Loading| Tier3{Tier 3: DeepSeek API}
    
    Tier3 -->|Sukses Valid JSON| Output
    Tier3 -->|Kredit Habis / Error| Tier4{Tier 4: Groq API LLaMA-3.3}
    
    Tier4 -->|Sukses Valid JSON| Output
    Tier4 -->|Timeout / Gagal Jaringan| Tier5[Tier 5: Local NLP Safety Net - KeyBERT + Template]
    
    Tier5 --> Output
```

1. **Tier 1 (Utama): Google Gemini API (`gemini-2.0-flash`):** Dipilih karena kecepatan inferensi tinggi dan pemahaman konteks Bahasa Indonesia yang sangat baik.
2. **Tier 2: Qwen2.5-7B-Instruct via Hugging Face Hub:** Model open-weight generasi terbaru dengan penalaran teknis unggul.
3. **Tier 3: DeepSeek API (`deepseek-chat`):** Model berkinerja tinggi dengan efisiensi biaya luar biasa.
4. **Tier 4: Groq LLaMA-3.3-70B-Versatile:** Inferensi perangkat keras LPU ultra-cepat saat penyedia cloud lain mengalami lonjakan latensi.
5. **Tier 5 (Final Safety Net): Local NLP Engine:** Jika seluruh koneksi internet luar terputus, sistem secara otomatis mengeksekusi mesin ekstraksi kata kunci lokal berbasis KeyBERT dan SentenceTransformer di peladen sendiri.

### 6.4 Ekstraksi Kata Kunci & Fallback Lokal (KeyBERT + SentenceTransformer)
Ketika beralih ke Tier 5, sistem menggunakan pustaka `KeyBERT` dengan model representasi `paraphrase-multilingual-MiniLM-L12-v2`.

Prinsip kerja KeyBERT:
1. Teks subbab diekstraksi menjadi kandidat n-gram kata (1-3 kata).
2. Teks dokumen utuh dan masing-masing kandidat kata dikonversi menjadi vektor embedding berdimensi 384.
3. Sistem menghitung kemiripan Cosine antara vektor kata dengan vektor dokumen utuh.
4. Kata dengan skor kemiripan tertinggi yang mewakili konsep esensial dokumen dipilih sebagai kata kunci target.

### 6.5 Generasi Distractor Semantis & Kuota Soal Berjenjang
Untuk membuat soal Pilihan Ganda (PG) dari kata kunci:
1. **Cloze Deletion:** Kalimat yang memuat kata kunci kunci diubah menjadi kalimat rumpang dengan mengganti kata target menjadi `_____`.
2. **Pencarian Distractor Semantik:** Opsi pengecoh (distractor) tidak boleh kata sembarang. Sistem menghitung jarak semantik (*semantic distance*) antara kata kunci benar dengan istilah teknis lain di dalam materi. Opsi pengecoh yang baik adalah kata yang berada dalam domain topik yang sama (misal: jika jawaban benar "Primary Key", maka distractor yang ideal adalah "Foreign Key", "Candidate Key", dan "Composite Key").
3. **Distribusi Kuota Soal Berjenjang:**
   - **Tingkat Subbab:** 4 Butir Pilihan Ganda + 1 Butir Esai (fokus pada penguasaan mikro).
   - **Tingkat Bab:** 10 Butir Pilihan Ganda + 3 Butir Esai (fokus pada integrasi antar-subbab).
   - **Tingkat Modul:** 10 Butir Pilihan Ganda + 5 Butir Esai (fokus pada pemahaman komprehensif kurikulum).

---

## BAB VII: PENILAIAN JAWABAN ESAI OTOMATIS (ASAG) MENGGUNAKAN INDOBERT

### 7.1 Konsep Automated Short Answer Grading (ASAG)
Soal Pilihan Ganda sangat efisien untuk menguji rekognisi fakta, namun gagal menguji kemampuan elaborasi tingkat tinggi mahasiswa. Di sisi lain, memeriksa ratusan jawaban esai mahasiswa secara manual membutuhkan waktu berhari-hari bagi dosen dan kerap diwarnai inkonsistensi subjektif (kelelahan pemeriksa).

CogniRetain mengimplementasikan modul **Automated Short Answer Grading (ASAG)** cerdas: mahasiswa mengetikkan jawaban dalam bahasa alami, lalu sistem mengevaluasi kedekatan makna konseptualnya terhadap kunci jawaban dosen secara objektif dalam hitungan milidetik.

### 7.2 Model Transformer Lokal: IndoBERT Fine-Tuned
Sistem tidak menggunakan API eksternal untuk menilai esai demi menjamin kecepatan dan privasi data akademik. Sistem memanfaatkan model **IndoBERT** (`indobert-adaptive-lms-v2` / `indobert-base-p1`) yang telah dilatih dan di-fine-tune pada korpus bahasa Indonesia teknis.

Arsitektur model:
- 12 Lapisan Transformer Encoder
- 768 Dimensi Representasi Vektor Tersembunyi (*Hidden Size*)
- 12 Self-Attention Heads
- Kontekstual Dua Arah (*Bidirectional Contextualization*)

### 7.3 Komputasi Cosine Similarity Antar Vektor Kontekstual
Proses penilaian esai berlangsung melalui tahapan matematis berikut:
1. Kunci jawaban dosen ($K$) dan jawaban mahasiswa ($J$) ditokenisasi dan diproses oleh IndoBERT untuk menghasilkan representasi vektor rata-rata terbobot (*mean pooling*) berdimensi 768:
   $$\vec{v}_K \in \mathbb{R}^{768}, \quad \vec{v}_J \in \mathbb{R}^{768}$$
2. Menghitung sudut kemiripan semantik menggunakan metrik **Cosine Similarity**:
   $$\text{Similarity}(\vec{v}_K, \vec{v}_J) = \frac{\vec{v}_K \cdot \vec{v}_J}{\|\vec{v}_K\| \|\vec{v}_J\|} = \frac{\sum_{i=1}^{768} v_{K,i} v_{J,i}}{\sqrt{\sum_{i=1}^{768} (v_{K,i})^2} \sqrt{\sum_{i=1}^{768} (v_{J,i})^2}}$$
3. Nilai kemiripan berada pada rentang $[0.0, 1.0]$.
4. Sistem menerapkan fungsi pembobotan kalibrasi non-linear untuk mengonversi kemiripan semantik menjadi skor kelulusan angka:
   - Skor $\ge 0.75$: Jawaban Sangat Tepat (Bobot 100%)
   - Skor $0.60 - 0.74$: Jawaban Mendekati / Cukup Tepat (Bobot 75%)
   - Skor $0.45 - 0.59$: Jawaban Parsial (Bobot 50%)
   - Skor $< 0.45$: Jawaban Kurang Relevan / Salah (Bobot 0%)

### 7.4 Optimasi Eksekusi: Multithreading CPU, Thread Pool, & Warmup JIT
Komputasi tensor PyTorch pada CPU standar sering menjadi hambatan performa. CogniRetain menerapkan tiga teknik rekayasa optimasi pada `app/services/essay_scorer.py`:
1. **Eksploitasi Multithreading CPU:**
   ```python
   _cpu_count = os.cpu_count() or 4
   torch.set_num_threads(max(4, _cpu_count))
   torch.set_num_interop_threads(max(2, _cpu_count // 2))
   ```
2. **Isolasi Non-Blocking Thread Pool:**
   Eksekusi inferensi dibungkus menggunakan `asyncio.to_thread` agar loop asinkron FastAPI tidak terhenti saat memproses vektor:
   ```python
   score = await asyncio.to_thread(grade_essay_answer, student_text, answer_key)
   ```
3. **Pra-Kalkulasi Vektor Kunci Jawaban:**
   Vektor embedding dari kunci jawaban dosen dihitung **satu kali saja** saat soal divalidasi ke basis data dan disimpan dalam kolom `questions.answer_embedding`. Saat ujian berlangsung, sistem hanya perlu menghitung vektor dari jawaban mahasiswa, memangkas 50% beban inferensi.

### 7.5 Fallback Fast Scorer (TF-IDF Cosine Similarity)
Jika memori peladen mengalami lonjakan ekstrem yang menyebabkan alokasi PyTorch gagal, sistem secara transparan beralih ke mesin pembanding cepat berbasis **TF-IDF n-gram (1-3 word combinations)** dan Cosine Similarity matriks renggang (*sparse matrix* via NumPy/SciPy), sehingga proses submit ujian mahasiswa tidak pernah mengalami *crash* atau *500 Internal Server Error*.

---

## BAB VIII: ALGORITMA SPACING & RETENSI MEMORI SUPERMEMO 2 (SM-2)

### 8.1 Teori Kurva Lupa & Interval Pengulangan Optimal
Tujuan utama algoritma spaced repetition adalah memproyeksikan kurva lupa personal mahasiswa untuk setiap topik bahasan. Setiap kali materi diuji kembali dan berhasil dijawab benar, laju penurunan kurva lupa melambat secara eksponensial. Akibatnya, jarak waktu (*interval*) pengulangan dapat direnggangkan lebih jauh tanpa kehilangan retensi.

### 8.2 Parameter Matematis Algoritma SuperMemo 2
Algoritma SM-2 mengelola 4 variabel keadaan (*state variables*) untuk setiap mahasiswa pada setiap segmen materi:
1. $q$ (**Quality of Response**): Nilai kualitas ingatan pembelajar berskala bilangan bulat $[0, 5]$.
2. $EF$ (**Easiness Factor**): Faktor kemudahan materi, dengan nilai dasar awal $2.5$ dan batas bawah minimum $1.3$.
3. $n$ (**Repetition Count**): Jumlah frekuensi keberhasilan pengulangan berturut-turut.
4. $I$ (**Interval**): Jarak waktu dalam satuan hari sebelum materi harus diujikan kembali.

Rumus penyesuaian Easiness Factor ($EF'$):
$$EF' = EF + (0.1 - (5 - q) \times (0.08 + (5 - q) \times 0.02))$$
$$\text{Jika } EF' < 1.3, \quad \text{maka } EF' = 1.3$$

Rumus kalkulasi interval pengulangan berikutnya ($I(n)$):
$$I(n) = \begin{cases} 
1 \text{ hari}, & \text{jika } n = 1 \\
6 \text{ hari}, & \text{jika } n = 2 \\
\text{round}(I(n-1) \times EF'), & \text{jika } n > 2 
\end{cases}$$

Jika pada suatu sesi mahasiswa memperoleh nilai buruk ($q < 3$), retensi dianggap gagal:
$$n = 0, \quad I = 1 \text{ hari}$$
Materi akan segera dijadwalkan ulang untuk diulang keesokan harinya.

```python
# app/services/sm2_scheduler.py (Implementasi Produksi SM-2)
def calculate_sm2_schedule(
    quality: int,
    repetitions: int = 0,
    easiness_factor: float = 2.5,
    interval: int = 1
) -> Tuple[int, float, int, datetime]:
    q = max(0, min(5, quality))
    new_ef = easiness_factor + (0.1 - (5 - q) * (0.08 + (5 - q) * 0.02))
    if new_ef < 1.3:
        new_ef = 1.3

    if q < 3:
        new_reps = 0
        new_interval = 1
    else:
        new_reps = repetitions + 1
        if new_reps == 1:
            new_interval = 1
        elif new_reps == 2:
            new_interval = 6
        else:
            new_interval = int(round(interval * new_ef))

    next_review = datetime.utcnow() + timedelta(days=new_interval)
    return new_reps, round(new_ef, 4), new_interval, next_review
```

### 8.3 Pemetaan Nilai Ujian Kuis ke Skala Kualitas Ingatan (Quality Score)
Karena lembar kuis menghasilkan nilai persentase kontinu ($0.0 - 100.0\%$), sistem membutuhkan fungsi pemetaan (*mapping function*) ke dalam skala diskrit integer SM-2 ($q \in [0, 5]$):

$$\text{Fungsi Pemetaan } q(\text{Score}):$$
$$q = \begin{cases}
5, & \text{jika Skor } \ge 90\% \quad (\text{Penguasaan Sempurna Tanpa Ragu}) \\
4, & \text{jika } 75\% \le \text{Skor} < 90\% \quad (\text{Penguasaan Baik dengan Sedikit Ragu}) \\
3, & \text{jika } 60\% \le \text{Skor} < 75\% \quad (\text{Batas Minimal Retensi Terjaga}) \\
2, & \text{jika } 40\% \le \text{Skor} < 60\% \quad (\text{Gagal Mengingat, Banyak Salah}) \\
1, & \text{jika } 20\% \le \text{Skor} < 40\% \quad (\text{Hafalan Salah Fatal}) \\
0, & \text{jika Skor } < 20\% \quad (\text{Lupa Total / Blackout})
\end{cases}$$

### 8.4 Implementasi Daily Review, Deteksi Jatuh Tempo, & Pembersihan Jadwal Orphan
Di sisi pangkalan data, baris entri pada tabel `schedules` terus dipantau. Ketika waktu peladen melewati stempel waktu `next_review` ($\text{sekarang} \ge \text{next\_review}$), materi tersebut secara otomatis berstatus **Jatuh Tempo (Due)**.

Sistem menyertakan mekanisme pembersihan jadwal yatim (*orphan schedule cleanup*): jika seorang dosen menghapus suatu bab atau subbab materi dari kurikulum, relasi pengulangan pada tabel `schedules` yang merujuk pada entitas tersebut secara otomatis diidentifikasi dan dihapus agar tidak menimbulkan *error* saat mahasiswa membuka kuis review harian.

---

## BAB IX: REKAYASA ANTARMUKA & DESAIN PENGALAMAN PENGGUNA (UI/UX)

### 9.1 Filosofi Desain: Anti-Slop, Hirarki Visual, & Tipografi Modern
Antarmuka CogniRetain dirancang dengan menjauhi tampilan purwarupa yang generik dan membosankan (*anti-slop design system*). Setiap elemen visual memiliki tujuan kognitif:
- **Palet Warna Terkurasi:** Menggunakan kontras modern bernuansa *dark-slate* `#0f172a` dipadu dengan aksen biru safir `#2563eb` dan zamrud `#10b981` untuk indikator kelulusan.
- **Tipografi Bersih:** Memanfaatkan Google Fonts *Inter* dan *Outfit* yang memiliki keterbacaan tinggi (*optical sizing*) pada monitor komputer maupun layar sentuh gawai.
- **Ikonografi Konsisten:** Mengintegrasikan library vektor **Lucide Icons** secara komprehensif untuk seluruh elemen navigasi dan tombol aksi.

### 9.2 Tata Letak 3-Pane Flush Reader & Topbar Minimalis 60px
Membaca materi kuliah teknis membutuhkan konsentrasi mendalam tanpa distraksi. Antarmuka pembaca materi mahasiswa (`materi.html`) dirancang menggunakan **Tata Letak Menempel 3-Kolom (Flush Attached 3-Pane Layout)**:

```
+-------------------------------------------------------------------------+
| Topbar Reader Minimalis (Tinggi Presisi 60px)                          |
| [<- Kembali ke Kelas]            Mata Kuliah: Perancangan Basis Data    |
+-------------------+---------------------------------+-------------------+
| Pane Kiri (260px) | Pane Tengah (Area Baca Utama)   | Pane Kanan(320px) |
| Navigasi Utama    | - Pokok Konsep (Make It Stick)  | Daftar Isi Materi |
| Dashboard         | - Paragraf Penjelasan Lengkap   | (TOC Accordion)   |
| Kelas             | - Gambar Diagram Inline         | Bab 1             |
| Tugas             | - Tombol [Mulai Kuis Subbab]    |   Subbab 1.1 (v)  |
| Daily Review      |                                 |   Subbab 1.2 (*)  |
+-------------------+---------------------------------+-------------------+
```

- **Topbar Minimalis 60px:** Memangkas header dashboard biasa yang tebal, menyisakan bilah navigasi ringkas untuk memaksimalkan ketinggian vertikal area membaca.
- **Pane Kanan Collapsible:** Berisi pohon hierarki Modul $\rightarrow$ Bab $\rightarrow$ Subbab. Menggunakan prinsip *text-only minimalis*: item daftar isi menyajikan judul secara bersih tanpa badge warna-warni yang mengalihkan perhatian, dengan penanda latar belakang abu-abu transparan pada materi yang sedang aktif dibuka.

### 9.3 Komponen Accordion Struktur Bertingkat GPU-Accelerated
Pohon daftar isi pada panel samping memanfaatkan komponen akordeon bertingkat yang dioptimalkan dengan akselerasi GPU:
- Transisi animasi ekspansi menggunakan kurva bezier `0.35s cubic-bezier(0.4, 0, 0.2, 1)`.
- Ikon panah penunjuk (*chevron*) berotasi halus 90 derajat (`transform: rotate(-90deg)`) saat folder bab dibuka atau ditutup.
- Tombol ciutkan panel kanan (`.right-sidebar-toggle-btn`) memungkinkan mahasiswa menyembunyikan daftar isi hingga berubah menjadi tab kapsul melayang di tepi layar, memberikan keleluasaan penuh pada teks materi tengah.

### 9.4 Desain Interaksi Kognitif: Modal Priming & Blocking Daily Review
1. **Modal Dialog Priming Metakognitif:**
   Didesain sebagai *gatekeeper* interaktif. Ketika mahasiswa mengklik materi baru, jendela modal muncul di tengah layar dengan latar belakang gelap (*backdrop blur*). Mahasiswa diwajibkan mengetikkan pemikiran awalnya di dalam kotak teks panjang (`textarea`) sebelum tombol "Buka Materi Pembelajaran" aktif.
2. **Blocking Modal Daily Review:**
   Jika terdapat kuis Spaced Repetition yang telah jatuh tempo, mahasiswa yang mengunjungi dashboard akan dihadang oleh modal darurat yang tidak dapat ditutup (*non-dismissable modal*). Tombol keluar dihilangkan, penekanan tombol keyboard `Escape` dinonaktifkan, dan klik di luar modal dicegah. Hal ini memastikan mahasiswa mendahulukan pengulangan materi lama sebelum menumpuk materi baru.

### 9.5 Tampilan Responsif Seluler & Aksesibilitas Touch Target (44x44px)
Seluruh halaman web responsif terhadap perubahan ukuran layar (Media Query Breakpoint: Mobile $\le 768\text{px}$, Tablet $\le 1024\text{px}$, Desktop $> 1024\text{px}$):
- Pada layar seluler, panel navigasi kiri dan kanan bertransformasi menjadi laci geser (*off-canvas drawer*).
- Setiap tombol aksi, tautan menu, dan radio button pilihan ganda dirancang dengan padding minimum untuk memenuhi standar aksesibilitas internasional: **daerah sentuh minimum $44 \times 44$ piksel**, mencegah terjadinya salah pencet saat mahasiswa mengerjakan kuis menggunakan jari ponsel.

---

## BAB X: PENGUJIAN PERANGKAT LUNAK & EVALUASI AKADEMIK

### 10.1 Black Box Testing (Boundary Value Analysis & Equivalence Partitioning)
Pengujian fungsionalitas sistem dilakukan melalui metode **Black Box Testing** tanpa melihat struktur kode internal, menggunakan dua teknik pengujian terstruktur:
1. **Boundary Value Analysis (BVA):** Menguji nilai-nilai pada batas kritis sistem.
   - Ambang kelulusan kuis: Nilai $69.9\%$ menghasilkan status **TIDAK LULUS** (materi berikutnya terkunci), sedangkan nilai $70.0\%$ menghasilkan status **LULUS** (gembok terbuka).
   - Batas panjang input priming: Input 0 karakter ditolak, input 1 karakter diterima.
   - Batas Easiness Factor SM-2: Penurunan berulang kali diuji untuk membuktikan $EF$ tidak pernah tembus di bawah angka batas dasar $1.3$.
2. **Equivalence Partitioning (EP):** Mengelompokkan jenis masukan berkas (PDF valid, PDF terenkripsi sandi, DOCX valid, format tidak didukung seperti EXE/MP4) untuk memastikan pesan kesalahan tertangani dengan ramah pengguna tanpa memicu kegagalan peladen (*graceful degradation*).

### 10.2 Uji Korelasi Penilaian Esai AI vs Dosen: Spearman Rank Correlation Coefficient (SRCC)
Untuk memvalidasi keandalan model IndoBERT dalam menilai jawaban esai mahasiswa secara akademis, dilakukan uji korelasi peringkat statistik terhadap sampel jawaban esai mahasiswa ($n$ sampel). Nilai yang diberikan oleh dosen pengampu dibandingkan dengan skor yang dihasilkan oleh AI menggunakan rumus **Spearman Rank Correlation Coefficient (SRCC)**:

$$\rho = 1 - \frac{6 \sum_{i=1}^n d_i^2}{n(n^2 - 1)}$$

di mana:
- $\rho$ = Koefisien korelasi peringkat Spearman (berkisar antara $-1.0$ hingga $+1.0$).
- $d_i$ = Selisih antara peringkat nilai dosen dengan peringkat skor IndoBERT untuk mahasiswa ke-$i$.
- $n$ = Jumlah total sampel jawaban mahasiswa yang diuji.

**Standar Keberhasilan Evaluasi:** Sistem dinyatakan valid dan layak digunakan apabila nilai $\rho \ge 0.70$ ($p < 0.01$), yang menunjukkan korelasi positif yang sangat kuat dan konsisten antara pertimbangan dosen ahli dengan mesin penilaian otomatis.

### 10.3 Pengujian Aspek Kegunaan: System Usability Scale (SUS)
Evaluasi pengalaman pengguna (*usability*) diuji secara empiris menggunakan instrumen standar industri **System Usability Scale (SUS)** kepada 30 responden mahasiswa setelah menggunakan platform selama satu semester.

Kuesioner terdiri dari 10 pertanyaan skala Likert (1 = Sangat Tidak Setuju, 5 = Sangat Setuju). Aturan perhitungan skor SUS:
- Untuk item ganjil (pernyataan positif): Skor kontribusi = $\text{Jawaban} - 1$.
- Untuk item genap (pernyataan negatif): Skor kontribusi = $5 - \text{Jawaban}$.
- Jumlahkan seluruh skor kontribusi (10 item), lalu kalikan totalnya dengan angka $2.5$ untuk menghasilkan skor akhir SUS dengan rentang $0 - 100$.

**Kriteria Penilaian SUS:** Rata-rata skor SUS industri adalah **68**. Skor di atas 70 menunjukkan kategori *Good*, dan skor di atas 80 masuk kategori *Excellent* (Grade A).

### 10.4 Desain Eksperimen Pedagogis: Randomized Controlled Trial (RCT) Desain PICOT
Untuk membuktikan secara ilmiah bahwa prinsip *Make It Stick* di CogniRetain meningkatkan retensi memori mahasiswa dibanding metode belajar konvensional, dirancang skema riset **Randomized Controlled Trial (RCT)** dengan kerangka **PICOT**:
- **Population (P):** Mahasiswa semester aktif pengontrak mata kuliah Perancangan Basis Data.
- **Intervention (I):** Pembelajaran mandiri menggunakan platform CogniRetain LMS (retrieval practice berjenjang, priming, dan daily review SM-2).
- **Comparison (C):** Kelompok kontrol yang belajar materi diktat yang sama menggunakan metode membaca konvensional (*rereading/cramming*).
- **Outcome (O):** Skor retensi ingatan jangka panjang pada ujian komprehensif mendadak yang digelar 30 hari pasca-pembelajaran.
- **Time (T):** Durasi intervensi 6 pekan pembelajaran aktif + evaluasi retensi pada hari ke-30 pasca-intervensi.

---

## BAB XI: PENYEBARAN PRODUKSI (DEPLOYMENT), DEVOPS, & PEMELIHARAAN VPS

### 11.1 Topologi Server Produksi: Linux Ubuntu VPS & Nginx Reverse Proxy
Aplikasi CogniRetain berjalan pada lingkungan peladen virtual berbasis komputasi awan (**Cloud VPS**) dengan sistem operasi **Ubuntu 22.04 / 24.04 LTS** (Alamat IP Produksi: `72.62.254.28`).

Arsitektur lalu lintas jaringan:
1. Permintaan dari peramban klien masuk melalui porta standar web HTTP (80) atau HTTPS (443).
2. **Nginx Web Server** menerima koneksi, menangani enkripsi SSL/TLS, menyajikan berkas statis (gambar, CSS, JS) secara langsung dari disk, dan meneruskan request dinamis (*reverse proxy*) ke peladen aplikasi Python internal yang mendengarkan pada `127.0.0.1:8000`.

Cuplikan berkas konfigurasi Nginx (`/etc/nginx/sites-available/cogniretain`):
```nginx
server {
    listen 80;
    server_name 72.62.254.28;

    client_max_body_size 64M;

    location /static/ {
        alias /var/www/cogniretain/app/static/;
        expires 30d;
        add_header Cache-Control "public, no-transform";
    }

    location /storage/uploads/ {
        alias /var/www/cogniretain/storage/uploads/;
        expires 7d;
    }

    location / {
        proxy_pass http://127.0.0.1:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
        proxy_read_timeout 300s;
        proxy_connect_timeout 75s;
    }
}
```

### 11.2 Kontainerisasi: Dockerfile Multi-Stage & Docker Compose
Untuk portabilitas lintas infrastruktur, sistem dilengkapi konfigurasi kontainer Docker.

```dockerfile
# Dockerfile Multi-Stage Produksi
FROM python:3.12-slim AS base

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    DEBIAN_FRONTEND=noninteractive

WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    curl \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

EXPOSE 8000

CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000", "--workers", "2"]
```

### 11.3 Konfigurasi Layanan Bare-Metal Systemd (cogniretain.service)
Untuk performa inferensi PyTorch maksimal tanpa overhead virtualisasi, aplikasi dijalankan sebagai *system service* menggunakan manajer daemon **Systemd** (`/etc/systemd/system/cogniretain.service`):

```ini
[Unit]
Description=CogniRetain LMS FastAPI Daemon Service
After=network.target

[Service]
User=root
WorkingDirectory=/var/www/cogniretain
Environment="PATH=/var/www/cogniretain/venv/bin"
EnvironmentFile=/var/www/cogniretain/.env
ExecStart=/var/www/cogniretain/venv/bin/uvicorn main:app --host 127.0.0.1 --port 8000 --workers 2
Restart=always
RestartSec=5
StandardOutput=journal
StandardError=journal

[Install]
WantedBy=multi-user.target
```

Perintah aktivasi layanan di Linux:
```bash
systemctl daemon-reload
systemctl enable cogniretain
systemctl restart cogniretain
systemctl status cogniretain
```

### 11.4 Pipeline Deployment Cepat 1-Klik (PowerShell & Bash SCP/Git)
Untuk mempercepat siklus iterasi dari komputer pengembangan lokal Windows ke peladen VPS tanpa perlu melakukan SSH manual secara berulang, disediakan perintah satu baris otomatis:

#### Perintah PowerShell 1-Klik (Windows):
```powershell
scp "app/models.py" root@72.62.254.28:/var/www/cogniretain/app/models.py ; scp "app/routers/lecturer_router.py" root@72.62.254.28:/var/www/cogniretain/app/routers/lecturer_router.py ; scp "app/routers/student_router.py" root@72.62.254.28:/var/www/cogniretain/app/routers/student_router.py ; ssh root@72.62.254.28 "systemctl restart cogniretain && systemctl status cogniretain --no-pager"
```

#### Perintah Git Push & Pull (Repositori):
```bash
git add . && git commit -m "Pembaruan modul retensi dan kuis AI" && git push origin main && ssh root@72.62.254.28 "cd /var/www/cogniretain && git pull origin main && systemctl restart cogniretain && systemctl status cogniretain --no-pager"
```

### 11.5 Strategi Pencadangan Database, Log Rotation, & Troubleshooting
1. **Pemantauan Log Real-time:**
   ```bash
   journalctl -u cogniretain -f
   ```
2. **Pencadangan Basis Data Otomatis:**
   Skrip cron harian dijalankan pada pukul 02.00 dini hari untuk mencadangkan database PostgreSQL/SQLite ke direktori arsip terkompresi:
   ```bash
   sqlite3 /var/www/cogniretain/cogniretain.db ".backup '/var/backups/cogniretain_$(date +\%Y\%m\%d).db'"
   ```
3. **Penyelamatan Kehabisan Memori (OOM Killer):**
   Model IndoBERT membutuhkan ruang memori sekitar 1.2 GB RAM. Pada peladen VPS dengan RAM terbatas (2 GB), dikonfigurasikan partisi *swap file* sebesar 4 GB:
   ```bash
   fallocate -l 4G /swapfile && chmod 600 /swapfile && mkswap /swapfile && swapon /swapfile
   ```

---

## BAB XII: PENUTUP, EVALUASI PENGEMBANGAN, & RENCANA MASA DEPAN

### 12.1 Refleksi Hasil Pengembangan
Proyek pengembangan **CogniRetain LMS — Make It Stick** telah membuktikan bahwa integrasi sains psikologi kognitif dengan rekayasa kecerdasan buatan terapan mampu memecahkan salah satu tantangan paling fundamental dalam dunia pendidikan: ketidakefektifan belajar pasif.

Dengan mengharuskan mahasiswa melakukan penarikan ingatan aktif (*retrieval practice*), mematuhi ambang batas penguasaan 70%, mengisi elaborasi pemikiran awal (*priming*), dan mengikuti jadwal pengulangan berjarak adaptif (*Spaced Repetition SM-2*), platform ini mengubah peran teknologi dari sekadar gudang dokumen digital menjadi pembimbing kognitif mandiri.

### 12.2 Kelemahan dan Limitasi Sistem
Meskipun sistem telah berhasil beroperasi di lingkungan produksi, masih terdapat beberapa keterbatasan teknis:
1. **Ketergantungan Representasi Teks:** Model ekstraksi masih berfokus pada konten tekstual. Dokumen kuliah yang didominasi oleh gambar diagram tangan atau rumus matematika murni (LaTeX) belum dapat ditransformasi secara optimal menjadi butir soal otomatis.
2. **Skalabilitas Model Transformer Lokal:** Penggunaan model IndoBERT PyTorch pada CPU memerlukan alokasi thread yang cermat. Untuk melayani lebih dari 1.000 mahasiswa yang menempuh ujian secara serentak pada detik yang sama, diperlukan infrastruktur GPU khusus (*inference accelerator*) atau arsitektur komputasi terdistribusi (Celery worker).

### 12.3 Peluang Riset & Pengembangan Berkelanjutan
1. **Dukungan Multi-Tenancy:** Memperluas skema basis data agar platform dapat disewakan (*Software-as-a-Service / SaaS*) ke berbagai politeknik dan universitas lain di Indonesia dengan isolasi skema per kampus.
2. **Speech-to-Text untuk Jawaban Esai Lisan:** Menambahkan fitur bagi mahasiswa untuk menjawab soal esai menggunakan rekaman suara lisan, yang kemudian ditranskripsi oleh Whisper AI sebelum dinilai oleh IndoBERT, melatih artikulasi verbal mahasiswa teknik.
3. **Fine-Tuning On-Premise LLM Ringan:** Menggantikan panggilan API generasi soal eksternal (Gemini/Groq) dengan model bahasa open-source terkuantisasi (seperti Mistral-7B atau LLaMA-3.2-3B via Ollama/vLLM) yang berjalan langsung di server lokal kampus tanpa memerlukan koneksi internet eksternal sama sekali.

---

## LAMPIRAN TEKNIS

### Lampiran A: Panduan Instalasi Cepat (Quickstart Local Setup)

Ikuti langkah-langkah di bawah ini untuk menjalankan proyek di komputer lokal (Windows / Linux / macOS):

```bash
# 1. Clone repositori atau buka direktori proyek
cd "BISMILLAH JADI 2.0"

# 2. Buat dan aktifkan Virtual Environment Python
python -m venv venv
# Windows:
venv\Scripts\activate
# Linux/macOS:
source venv/bin/activate

# 3. Pasang seluruh dependensi pustaka
pip install --upgrade pip
pip install -r requirements.txt

# 4. Salin template konfigurasi variabel lingkungan
cp .env.example .env

# 5. Jalankan server pengembangan FastAPI
python main.py
# atau:
uvicorn main:app --reload --host 127.0.0.1 --port 8000
```
Buka peramban di alamat `http://127.0.0.1:8000`. Kredensial superadmin bawaan terisi otomatis saat inisialisasi awal sistem.

---

### Lampiran B: Spesifikasi Format Berkas CSV/Excel Registrasi Mahasiswa

Untuk mengimpor ratusan mahasiswa ke dalam kelas secara instan pada menu Admin, siapkan berkas spreadsheet (`.xlsx` atau `.csv`) dengan susunan baris pertama berupa header kolom persis seperti berikut:

| nama | nim | kelas | tahun_masuk | semester |
|---|---|---|---|---|
| Ahmad Dahlan | 202401001 | TI-2A | 2024 | 2 |
| Siti Fatimah | 202401002 | TI-2A | 2024 | 2 |
| Budi Santoso | 202401003 | TI-2A | 2024 | 2 |

*Aturan Sistem:*
- Kolom `nim` akan otomatis dijadikan `username` dan `password` default awal bagi mahasiswa.
- Kolom `kelas` harus mencantumkan nama kelas yang sudah dibuat sebelumnya di master data kelas.

---

### Lampiran C: Kamus Variabel Lingkungan (.env Configuration Matrix)

| Nama Variabel | Nilai Contoh / Default | Deskripsi Kegunaan |
|---|---|---|
| `DATABASE_URL` | `sqlite+aiosqlite:///./cogniretain.db` | Koneksi basis data (SQLite atau PostgreSQL Async). |
| `SECRET_KEY` | `super-secret-cogniretain-jwt-key-2026` | Kunci simetris enkripsi token otentikasi JWT. |
| `ALGORITHM` | `HS256` | Algoritma tanda tangan digital token JWT. |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | `1440` | Masa berlaku sesi login (1440 menit = 24 jam). |
| `GEMINI_API_KEY` | `AIzaSy...` | Kunci API Google AI Studio untuk Tier 1 Generator. |
| `HUGGINGFACE_API_KEY` | `hf_...` | Token API Hugging Face untuk Tier 2 (Qwen2.5). |
| `DEEPSEEK_API_KEY` | `sk-...` | Token API DeepSeek untuk Tier 3. |
| `GROQ_API_KEY` | `gsk_...` | Token API Groq Cloud untuk Tier 4. |
| `EMBEDDING_MODEL_PATH` | `./models/indobert-adaptive-lms-v2` | Direktori bobot model transformer IndoBERT lokal. |
| `BYPASS_EXAM_PROGRESSION` | `false` | Set `true` hanya saat pengujian untuk melewati syarat nilai 70%. |
| `ENABLE_DOCS` | `false` | Nonaktifkan `/docs` di produksi untuk mencegah reconnaissance. |

---

*Akhir Dokumen Buku Panduan Lengkap & Rekayasa Perangkat Lunak CogniRetain LMS (Make It Stick).*  
*Disusun untuk kemajuan ilmu pengetahuan, rekayasa kecerdasan buatan terapan, dan peningkatan mutu pendidikan vokasi teknologi Indonesia.*
