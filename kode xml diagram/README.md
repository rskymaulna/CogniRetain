# Kumpulan Kode XML Diagram Draw.io — CogniRetain LMS

Folder ini berisi kumpulan kode XML dan berkas rancangan diagram arsitektur, basis data, dan pemodelan sistem CogniRetain LMS yang siap diimpor atau dibuka langsung menggunakan **Draw.io** ([app.diagrams.net](https://app.diagrams.net/)) maupun ekstensi Draw.io di Visual Studio Code / Antigravity IDE.

---

## Daftar Berkas Diagram

| No | Nama Berkas | Judul Diagram | Deskripsi & Format |
|---|---|---|---|
| 01 | `01_arsitektur_makro_cogniretain.drawio.xml`<br>`01_arsitektur_makro_cogniretain.drawio` | **Diagram Arsitektur Makro Sistem (Versi Ringkas 6-Tier)** | Diagram kompak top-to-bottom yang pas dalam satu layar tanpa perlu zoom-out. Menggambarkan alur linear & terstruktur:<br>1. Klien Web (Mhs/Dosen/Admin)<br>2. Nginx Reverse Proxy (SSL, Static Cache)<br>3. Uvicorn ASGI Server (Systemd Daemon)<br>4. FastAPI Core & RBAC (3 Routers, JWT Cookie)<br>5. ORM & Basis Data (SQLAlchemy, PostgreSQL/SQLite, Staging)<br>6. Mesin AI & Kognitif (Multi-AI Cascade, IndoBERT, SM-2) |
| 02 | `02_activity_diagram_alur_belajar_mahasiswa.drawio.xml`<br>`02_activity_diagram_alur_belajar_mahasiswa.drawio` | **UML Activity Diagram: Siklus Belajar & Evaluasi Kognitif** | Menggunakan 3 Swimlane: **Mahasiswa**, **Server FastAPI & Basis Data**, dan **Mesin AI & SM-2**.<br>Merincikan seluruh alur:<br>• Intersepsi kuis Daily Review SM-2 yang jatuh tempo (Blocking Modal)<br>• Longtext Priming Modal sebelum materi baru<br>• Pembacaan materi 3-Pane Flush Reader & TOC Accordion<br>• Penyerahan lembar ujian kuis (PG Exact Match & Esai IndoBERT Cosine Sim 768-D)<br>• Percabangan kelulusan 70%: Lulus (Buka subbab baru & nafas SM-2) vs Tidak Lulus (Remedial & reset SM-2) |
| 03 | `03_wireframe_3pane_reader_layout.drawio.xml`<br>`03_wireframe_3pane_reader_layout.drawio` | **Wireframe Desain Antarmuka: 3-Pane Flush Reader Layout** | Representasi visual antarmuka pembacaan materi mahasiswa (`materi.html`) dengan spesifikasi ukuran presisi:<br>• **Topbar Minimalis:** Tinggi 60px (Tombol Kembali, Badge Matkul, Profil & Avatar Mahasiswa)<br>• **Pane Kiri:** Lebar 260px (Sidebar Navigasi Tetap: Dashboard, Kelas, Tugas, Daily Review)<br>• **Pane Tengah:** Lebar Fluid ~540px (Breadcrumb, Judul H1, Badge Priming, Teks Materi, Diagram ERD Inline, Bottom Bar Navigasi & Tombol Mulai Ujian)<br>• **Pane Kanan:** Lebar 320px (Daftar Isi Struktur Modul Bertingkat / TOC Accordion Collapsible, Node Aktif, Node Terkunci, & Ujian Modul 60m) |
| 04 | `04_arsitektur_multi_ai_cascade.drawio.xml`<br>`04_arsitektur_multi_ai_cascade.drawio` | **Arsitektur Multi-AI Provider Cascade 5-Tingkat** | Alur komprehensif pembangkit soal otomatis berbasis Retrieval Practice:<br>1. **Input & Pre-processing:** Dosen Trigger, Distribusi Kuota (Subbab: 4 PG + 1 Esai, Bab: 10 PG + 3 Esai, Modul: 10 PG + 5 Esai), Smart Batch Splitter (>15 butir), Standardized Prompt Builder.<br>2. **5-Tier Failover Cascade:** Tier 1 Google Gemini (`gemini-2.0-flash`), Tier 2 Hugging Face (`Qwen2.5-7B-Instruct`), Tier 3 DeepSeek (`deepseek-chat`), Tier 4 Groq LPU Hardware (`llama-3.3-70b-versatile` / xAI Grok), Tier 5 Local On-Premise Safety Net (KeyBERT + SentenceTransformer `MiniLM-L12-v2` + Cloze deletion + Cosine distractor).<br>3. **Resilient JSON Parser:** Code-fence stripper, loose parser, outer-delimiter trimmer, balanced-brackets recovery.<br>4. **Human-in-the-Loop & Database:** Draf Staging JSON (`storage/staging/questions/`), Antarmuka Kurasi Dosen, & Bank Soal Produksi tabel `questions`.<br>5. **Matriks Komparasi 5 Tier:** Latensi, biaya, kebutuhan API key/jaringan, dan peran strategis SLA 99.9%. |

---

## Cara Menggunakan Berkas di Draw.io

### Cara 1: Buka Lewat Web Draw.io (app.diagrams.net)
1. Buka peramban dan akses alamat: [https://app.diagrams.net/](https://app.diagrams.net/)
2. Pada dialog awal, pilih **"Open Existing Diagram"** (Buka Diagram yang Ada).
3. Pilih salah satu berkas dari folder ini:
   - `01_arsitektur_makro_cogniretain.drawio.xml` atau
   - `01_arsitektur_makro_cogniretain.drawio`
4. Diagram akan langsung terbuka secara instan dengan layout kompak, proporsional, dan sangat mudah dibaca.

### Cara 2: Salin-Tempel Kode XML (Import via XML Text)
1. Buka file `.drawio.xml` di text editor, lalu salin seluruh kodenya (`Ctrl + A` lalu `Ctrl + C`).
2. Di canvas Draw.io, klik menu bar atas: **Arrange** $\rightarrow$ **Insert** $\rightarrow$ **Advanced** $\rightarrow$ **XML...** (atau tombol **+** di toolbar $\rightarrow$ **Advanced** $\rightarrow$ **XML**).
3. Tempelkan (*paste*) kode XML ke dalam kotak dialog, lalu klik tombol **"Insert"**.

### Cara 3: Lewat Ekstensi Draw.io di VS Code
1. Pasang ekstensi **Draw.io Integration** di editor.
2. Klik berkas `01_arsitektur_makro_cogniretain.drawio` langsung dari sidebar Explorer.
3. Diagram akan terbuka dalam mode interaktif visual langsung di dalam editor.
