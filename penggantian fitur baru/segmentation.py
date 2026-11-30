"""
segmentation.py
================
Modul deteksi struktur Bab/Subbab dari file materi (Docx, PDF, TXT)
TANPA model AI generatif -- murni memakai metadata file (heading style,
bookmark PDF, ukuran font) dan pola regex penomoran sebagai fallback.

Output akhir: list of dict segmen terurut, tiap segmen punya:
    {
        "level": "bab" | "subbab",
        "title": str,
        "text": str,          # isi teks di bawah heading tsb sampai heading berikutnya
        "order": int,         # urutan kemunculan
        "source": str         # metode deteksi yang dipakai (untuk transparansi/debug)
    }

Struktur ini masih perlu "dikonfirmasi" oleh Dosen di UI (edit judul/gabung/split)
sebelum disimpan permanen sebagai baris Chapters/Subchapters -- sesuai desain
FR-19 (Dosen dapat mengedit & reorder struktur).
"""

import re
from dataclasses import dataclass, field
from typing import List, Optional


@dataclass
class Segment:
    level: str          # "bab" atau "subbab"
    title: str
    text: str = ""
    order: int = 0
    source: str = ""     # "docx_heading" | "pdf_bookmark" | "pdf_font_heuristic" | "regex"


# ---------------------------------------------------------------------------
# Pola regex umum untuk dokumen akademik Indonesia (dipakai sebagai fallback
# ketika file tidak punya metadata struktural sama sekali, mis. TXT polos).
# ---------------------------------------------------------------------------
BAB_PATTERN = re.compile(
    r"^\s*(BAB\s+[IVXLCDM\d]+)\b[\s:.\-]*(.*)$", re.IGNORECASE
)
SUBBAB_PATTERN = re.compile(
    r"^\s*(\d+\.\d+)\b[\s:.\-]*(.*)$"
)


# ---------------------------------------------------------------------------
# 1) DOCX -- baca gaya Heading langsung dari metadata XML file
# ---------------------------------------------------------------------------
def extract_from_docx(path: str) -> List[Segment]:
    from docx import Document

    doc = Document(path)
    segments: List[Segment] = []
    current: Optional[Segment] = None
    order = 0

    for para in doc.paragraphs:
        style_name = (para.style.name or "").lower()
        text = para.text.strip()
        if not text:
            continue

        if "heading 1" in style_name:
            order += 1
            current = Segment(level="bab", title=text, order=order, source="docx_heading")
            segments.append(current)
        elif "heading 2" in style_name:
            order += 1
            current = Segment(level="subbab", title=text, order=order, source="docx_heading")
            segments.append(current)
        else:
            # paragraf isi -> masuk ke segmen aktif terakhir
            if current is not None:
                current.text += (text + "\n")
            # jika belum ada heading sama sekali di awal dokumen, teks itu
            # akan tertampung nanti lewat fallback regex di layer atas.

    return segments


# ---------------------------------------------------------------------------
# 2) PDF -- coba 3 lapis: bookmark -> font-size heuristic -> regex
# ---------------------------------------------------------------------------
def extract_from_pdf(path: str) -> List[Segment]:
    import fitz  # PyMuPDF

    doc = fitz.open(path)

    # --- Lapis 1: bookmark/outline internal PDF ---
    toc = doc.get_toc()  # list of [level, title, page_number]
    if toc:
        return _segments_from_pdf_bookmark(doc, toc)

    # --- Lapis 2: heuristik ukuran font ---
    font_segments = _segments_from_pdf_font_heuristic(doc)
    if font_segments:
        return font_segments

    # --- Lapis 3: fallback regex atas teks polos hasil ekstraksi ---
    full_text = "\n".join(page.get_text() for page in doc)
    return _segments_from_regex(full_text)


def _segments_from_pdf_bookmark(doc, toc) -> List[Segment]:
    segments: List[Segment] = []
    for i, (level, title, page_num) in enumerate(toc):
        seg_level = "bab" if level == 1 else "subbab"
        segments.append(Segment(level=seg_level, title=title.strip(),
                                 order=i + 1, source="pdf_bookmark"))

    # isi teks tiap segmen = teks dari halaman awal segmen ini
    # sampai sebelum halaman awal segmen berikutnya
    for i, (level, title, page_num) in enumerate(toc):
        start_page = page_num - 1  # PyMuPDF pakai index 0
        end_page = (toc[i + 1][2] - 1) if i + 1 < len(toc) else doc.page_count
        text_chunks = [doc[p].get_text() for p in range(max(start_page, 0), end_page)]
        segments[i].text = "\n".join(text_chunks)

    return segments


def _segments_from_pdf_font_heuristic(doc) -> List[Segment]:
    """
    Kelompokkan ukuran font yang muncul di dokumen. Ukuran terbesar & jarang
    muncul (biasanya < 5% baris) dianggap kandidat heading Bab, ukuran
    terbesar kedua kandidat heading Subbab. Ini heuristik statistik murni,
    tanpa model AI.
    """
    from collections import Counter

    font_sizes = []
    lines_info = []  # (page_no, text, size)

    for page_no, page in enumerate(doc):
        blocks = page.get_text("dict")["blocks"]
        for block in blocks:
            for line in block.get("lines", []):
                for span in line.get("spans", []):
                    text = span["text"].strip()
                    if not text:
                        continue
                    size = round(span["size"], 1)
                    font_sizes.append(size)
                    lines_info.append((page_no, text, size))

    if not font_sizes:
        return []

    size_freq = Counter(font_sizes)
    body_size = size_freq.most_common(1)[0][0]  # ukuran paling sering = teks isi
    heading_sizes = sorted([s for s in size_freq if s > body_size], reverse=True)

    if not heading_sizes:
        return []  # tidak ada font lebih besar dari body -> heuristik gagal, pakai fallback lain

    bab_size = heading_sizes[0]
    subbab_size = heading_sizes[1] if len(heading_sizes) > 1 else None

    segments: List[Segment] = []
    current: Optional[Segment] = None
    order = 0

    for page_no, text, size in lines_info:
        if size == bab_size:
            order += 1
            current = Segment(level="bab", title=text, order=order, source="pdf_font_heuristic")
            segments.append(current)
        elif subbab_size is not None and size == subbab_size:
            order += 1
            current = Segment(level="subbab", title=text, order=order, source="pdf_font_heuristic")
            segments.append(current)
        else:
            if current is not None:
                current.text += (text + "\n")

    return segments


# ---------------------------------------------------------------------------
# 3) TXT / fallback umum -- regex pola penomoran "BAB n" dan "n.n"
# ---------------------------------------------------------------------------
def extract_from_txt(path: str) -> List[Segment]:
    with open(path, "r", encoding="utf-8") as f:
        full_text = f.read()
    return _segments_from_regex(full_text)


def _segments_from_regex(full_text: str) -> List[Segment]:
    lines = full_text.splitlines()
    segments: List[Segment] = []
    current: Optional[Segment] = None
    order = 0

    for line in lines:
        stripped = line.strip()
        if not stripped:
            continue

        bab_match = BAB_PATTERN.match(stripped)
        subbab_match = SUBBAB_PATTERN.match(stripped)

        if bab_match:
            order += 1
            title = (bab_match.group(1) + " " + bab_match.group(2)).strip()
            current = Segment(level="bab", title=title, order=order, source="regex")
            segments.append(current)
        elif subbab_match:
            order += 1
            title = (subbab_match.group(1) + " " + subbab_match.group(2)).strip()
            current = Segment(level="subbab", title=title, order=order, source="regex")
            segments.append(current)
        else:
            if current is not None:
                current.text += (stripped + "\n")

    return segments


# ---------------------------------------------------------------------------
# Entry point umum: pilih extractor sesuai ekstensi file
# ---------------------------------------------------------------------------
def extract_structure(path: str) -> List[Segment]:
    ext = path.lower().rsplit(".", 1)[-1]
    if ext == "docx":
        segments = extract_from_docx(path)
    elif ext == "pdf":
        segments = extract_from_pdf(path)
    elif ext == "txt":
        segments = extract_from_txt(path)
    else:
        raise ValueError(f"Format file tidak didukung: .{ext}")

    # bersihkan whitespace berlebih pada tiap segmen (pembersihan ringan, non-AI)
    for seg in segments:
        seg.text = re.sub(r"\n{3,}", "\n\n", seg.text).strip()

    return segments


def group_into_bab_subbab(segments: List[Segment]) -> dict:
    """
    Susun list segmen datar menjadi struktur bertingkat:
    { "Bab 1 judul": {"text": ..., "subbab": [{"title":..., "text":...}, ...]}, ... }
    Berguna untuk pratinjau di UI Dosen sebelum konfirmasi.
    """
    structure = {}
    current_bab = None

    for seg in segments:
        if seg.level == "bab":
            current_bab = seg.title
            structure[current_bab] = {"text": seg.text, "subbab": []}
        elif seg.level == "subbab":
            if current_bab is None:
                # subbab muncul sebelum ada Bab terdeteksi -> anggap Bab default
                current_bab = "Bab (tanpa judul terdeteksi)"
                structure[current_bab] = {"text": "", "subbab": []}
            structure[current_bab]["subbab"].append({"title": seg.title, "text": seg.text})

    return structure


def save_structure_json(structure: dict, output_path: str) -> None:
    """
    Simpan hasil segmentasi sebagai file JSON draft/staging -- BUKAN
    langsung ke database. Ini setara dengan pola staging JSON yang sudah
    dipakai untuk soal (storage/staging/questions/) di desain sistem utama.
    File ini masih berstatus "draft" sampai Dosen mengonfirmasinya di UI.
    """
    import json
    import os

    os.makedirs(os.path.dirname(output_path) or ".", exist_ok=True)
    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(structure, f, ensure_ascii=False, indent=2)


if __name__ == "__main__":
    import sys
    import os

    if len(sys.argv) < 2:
        print("Penggunaan: python segmentation.py <path_file.docx|.pdf|.txt> [output.json]")
        sys.exit(1)

    input_path = sys.argv[1]
    segs = extract_structure(input_path)
    structure = group_into_bab_subbab(segs)

    print(f"Terdeteksi {len(segs)} segmen (metode: {segs[0].source if segs else '-'})\n")
    for bab_title, content in structure.items():
        print(f"BAB: {bab_title}")
        for sub in content["subbab"]:
            preview = sub["text"][:80].replace("\n", " ")
            print(f"  - Subbab: {sub['title']}  |  preview: {preview}...")

    # Simpan draft JSON ke disk (default: storage/staging/segmentation/<nama_file>.json)
    if len(sys.argv) >= 3:
        output_path = sys.argv[2]
    else:
        base_name = os.path.splitext(os.path.basename(input_path))[0]
        output_path = f"storage/staging/segmentation/{base_name}_draft.json"

    save_structure_json(structure, output_path)
    print(f"\nDraft struktur disimpan ke: {output_path}")
