# Prototipe Standalone: Segmentasi Materi & Generasi Soal (Non-AI Generatif)

Proyek kecil terpisah untuk menguji dua fitur inti CogniRetain **tanpa API
generatif berbayar (Gemini/GPT/dsb)**:

1. **`segmentation.py`** — deteksi struktur Bab/Subbab dari file Docx/PDF/TXT
   memakai metadata file (heading style, bookmark PDF, ukuran font) & regex,
   bukan model AI.
2. **`question_generation.py`** — generasi soal PG (cloze + distractor
   semantik) dan Esai (template + jawaban ekstraktif), memakai embedding
   ringan (bukan LLM generatif penuh).

## 1. Instalasi

Disarankan pakai virtual environment agar tidak bentrok dengan dependency lain:

```bash
python3 -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate

pip install -r requirements.txt
```

Isi `requirements.txt`:
```
python-docx==1.1.2
PyMuPDF==1.24.11
pdfplumber==0.11.4
sentence-transformers==3.1.1
keybert==0.8.5
scikit-learn==1.5.2
```

**Catatan koneksi internet**: `sentence-transformers` akan otomatis
mengunduh model embedding (`paraphrase-multilingual-MiniLM-L12-v2`, ±120MB)
dari HuggingFace **sekali saja** saat pertama kali dijalankan, lalu
tersimpan di cache lokal (`~/.cache/huggingface`). Setelah itu tidak perlu
internet lagi untuk menjalankan generasi soal.

## 2. Menjalankan Modul Segmentasi Saja

```bash
python segmentation.py sample_materi.txt
# atau
python segmentation.py path/ke/materi.docx
python segmentation.py path/ke/materi.pdf
```

Output: daftar Bab & Subbab yang terdeteksi beserta cuplikan isi teksnya,
dan metode deteksi yang dipakai (`docx_heading`, `pdf_bookmark`,
`pdf_font_heuristic`, atau `regex`) — berguna untuk debugging akurasi.

## 3. Menjalankan Modul Generasi Soal Saja

```bash
python question_generation.py sample_materi.txt subbab
# level bisa: subbab | bab | modul  (kuota soal mengikuti FR-23)
```

## 4. Menjalankan Alur Lengkap (Segmentasi -> Generate Soal)

```bash
python demo.py sample_materi.txt
```

## 5. Struktur Proyek

```
materi_soal_standalone/
├── requirements.txt
├── segmentation.py          # deteksi Bab/Subbab (non-AI)
├── question_generation.py   # generate soal PG & Esai (non-AI-generatif)
├── demo.py                  # contoh alur end-to-end
├── sample_materi.txt        # data contoh untuk uji coba
└── README.md
```

## 6. Catatan Integrasi ke Proyek Utama

- Kelas `LightweightQuestionGenerator` sebaiknya di-*instantiate* **satu
  kali saja** di level aplikasi (mis. saat FastAPI startup), bukan per
  request, karena proses load model punya overhead. Generate soal
  berikutnya jauh lebih cepat setelah model termuat.
- Model embedding yang dipakai di sini bisa **diganti** dengan model
  IndoBERT yang sudah dipakai di modul penilaian esai (asal kompatibel
  dengan `sentence-transformers`), supaya cukup satu model untuk dua
  keperluan (distractor/soal & penilaian jawaban).
- Hasil `extract_structure()` di `segmentation.py` **belum final** —
  sesuai FR-19, sebaiknya tetap ditampilkan ke Dosen sebagai draft untuk
  dikoreksi (gabung/split/ganti judul) sebelum disimpan permanen ke tabel
  `Chapters`/`Subchapters`.
- Fungsi `generate_pg()` bisa mengembalikan soal lebih sedikit dari target
  kuota jika materi terlalu pendek/kurang variatif (tidak cukup kandidat
  distractor). Perlu ditangani di lapisan pemanggil: retry dengan materi
  gabungan, atau tampilkan peringatan ke Dosen untuk menambah soal manual.
