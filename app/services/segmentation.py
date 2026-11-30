"""
segmentation.py
================
Modul deteksi struktur Bab/Subbab dari file materi (Docx, PDF)
TANPA model AI generatif -- murni memakai metadata file (heading style,
bookmark PDF, Daftar Isi/Table of Contents fisik, ukuran font, bold+regex)
dan pola regex sebagai fallback.

Juga mengekstrak gambar (inline images) dari DOCX/PDF dan menyisipkan
tag <img> di dalam content_text agar gambar tampil di halaman web.
"""

import os
import re
import hashlib
import time
from dataclasses import dataclass, field
from typing import List, Optional, Tuple, Set
from collections import Counter


# Direktori penyimpanan gambar yang diekstrak dari file materi
BASE_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
IMAGES_DIR = os.path.join(BASE_DIR, "storage", "uploads", "images")
os.makedirs(IMAGES_DIR, exist_ok=True)


@dataclass
class Segment:
    level: str          # "bab" atau "subbab"
    title: str
    text: str = ""
    order: int = 0
    source: str = ""


# ---------------------------------------------------------------------------
# Regex patterns
# ---------------------------------------------------------------------------
BAB_PATTERN = re.compile(
    r"^\s*(BAB\s+[IVXLCDM\d]+)\b[\s:.\-]*(.*)\s*$", re.IGNORECASE
)
SUBBAB_PATTERN = re.compile(
    r"^\s*(\d+\.\d+[\.\d]*)\s+(.*)\s*$"
)

# Pola khusus untuk teks bold di PDF: "BAB I", "BAB 1", dsb
PDF_BAB_RE = re.compile(r"^BAB\s+[IVXLCDM\d]+", re.IGNORECASE)
# Pola subbab: "1.1", "1.2.3", "10.5", dsb
PDF_SUBBAB_RE = re.compile(r"^\d+\.\d+[\.\d]*\s+\S")

# List/bullet detection
LIST_ITEM_RE = re.compile(
    r"^\s*(?:[a-zA-Z]\.|[a-zA-Z]\)|"
    r"\d+[\.\)]\s|"
    r"[\u2022\u2023\u25E6\u2043\u2219\u2013\u2014•●○▪▫–—-]\s|"
    r"\(\d+\)\s|"
    r"[ivxIVX]+[\.\)]\s)",
    re.UNICODE
)

# Code-like detection
CODE_LIKE_RE = re.compile(
    r"^\s*(?:SELECT|INSERT|UPDATE|DELETE|CREATE|ALTER|DROP|FROM|WHERE|JOIN|"
    r"LEFT|RIGHT|INNER|OUTER|FULL|GROUP|ORDER|HAVING|UNION|"
    r"def |class |import |from |if |for |while |return |print\(|"
    r"\{|\}|=>|->|<-|"
    r"[A-Z_]{2,}\s*\()",
    re.IGNORECASE
)

# ---------------------------------------------------------------------------
# Filter Non-Materi / Pendahuluan Dokumen (Hak Cipta, Kata Pengantar, dsb)
# ---------------------------------------------------------------------------
NON_MATERIAL_PATTERNS = [
    r"\bhak\s*cipta\b",
    r"\bsanksi\s*pelanggaran\b",
    r"\bcopyright\b",
    r"\bdisclaimer\b",
    r"\ball\s*rights\s*reserved\b",
    r"\bterms\s*of\s*use\b",
    r"\bkata\s*pengantar\b",
    r"\bkata\s*sambutan\b",
    r"\bprakata\b",
    r"\bpreface\b",
    r"\bforeword\b",
    r"\babout\s*the\s*tutorial\b",
    r"\babout\s*the\s*author\b",
    r"\babout\s*this\s*book\b",
    r"\babout\s*this\s*course\b",
    r"\baudience\b",
    r"\btarget\s*audience\b",
    r"\bprerequisites\b",
    r"\bdaftar\s*penyusun\b",
    r"\btim\s*penyusun\b",
    r"\btim\s*penulis\b",
    r"\bprofil\s*penulis\b",
    r"\bbiodata\s*penulis\b",
    r"\bsusunan\s*redaksi\b",
    r"\bdewan\s*redaksi\b",
    r"\bidentitas\s*(?:dan\s*)?pengesahan\b",
    r"\blembar\s*(?:identitas\s*)?(?:dan\s*)?pengesahan\b",
    r"\bhalaman\s*pengesahan\b",
    r"\blembar\s*pengesahan\b",
    r"\bhalaman\s*persetujuan\b",
    r"\blembar\s*persetujuan\b",
    r"\bdaftar\s*isi\b",
    r"\btable\s*of\s*contents\b",
    r"\bdaftar\s*konten\b",
    r"\bkandungan\b",
    r"\bcontents\b",
    r"\bdaftar\s*gambar\b",
    r"\bdaftar\s*tabel\b",
    r"\bdaftar\s*lampiran\b",
    r"\bdaftar\s*singkatan\b",
    r"\bdaftar\s*simbol\b",
    r"\bdaftar\s*istilah\b",
    r"\bdaftar\s*grafik\b",
    r"\bdaftar\s*diagram\b",
    r"\blist\s*of\s*figures\b",
    r"\blist\s*of\s*tables\b",
    r"\bpeta\s*kedudukan\s*modul\b",
    r"\bpeta\s*konsep\b",
    r"\bpetunjuk\s*penggunaan\b",
    r"\bdeskripsi\s*singkat\s*modul\b",
    r"\bdeskripsi\s*modul\b",
    r"\bhalaman\s*judul\b",
    r"\bjudul\s*utama\b",
    r"\bsampul\b",
    r"\bcover\b",
    r"\bglosarium\b",
    r"\bglossary\b",
    r"\bdaftar\s*pustaka\b",
    r"\bbibliografi\b",
    r"\bbibliography\b",
    r"\breferences\b",
    r"\breferensi\b",
    r"\bindex\b",
    r"\bindeks\b",
    r"\blampiran\b",
]

COMPILED_NON_MATERIAL_RE = re.compile("|".join(NON_MATERIAL_PATTERNS), re.IGNORECASE)


def is_non_material_section(title: str) -> bool:
    """
    Mengecek apakah sebuah judul segmen/heading merupakan bagian pendahuluan/pelengkap
    non-materi (Hak Cipta, Kata Pengantar, Daftar Penyusun, Lembar Pengesahan,
    Daftar Isi, Glosarium, Daftar Pustaka, dsb.) yang TIDAK boleh dilabeli sebagai Bab/Subbab materi pembelajaran.
    """
    if not title:
        return True
    cleaned_str = title.strip()
    if not cleaned_str:
        return True
    # Bersihkan prefix "BAB 1", "BAB I", "1.1", dsb.
    clean_t = re.sub(r"^(?:BAB\s+[IVXLCDM\d]+[\s:.\-]*|\d+[\.\d]*\s*)", "", cleaned_str, flags=re.IGNORECASE).strip()
    target = clean_t if clean_t else cleaned_str
    return bool(COMPILED_NON_MATERIAL_RE.search(target))


def clean_chapter_title(title: str) -> str:
    """
    Membersihkan prefix 'BAB 1:', 'BAB I -', dsb. dari judul Bab agar judul tersimpan bersih.
    """
    if not title:
        return ""
    cleaned = re.sub(r"^\s*BAB\s+[IVXLCDM\d]+[\s:.\-]*", "", title, flags=re.IGNORECASE).strip()
    return cleaned if cleaned else title.strip()


# ============================================================================
# Utility: image helpers
# ============================================================================
def _save_image_bytes(image_bytes: bytes, ext: str = "png") -> str:
    h = hashlib.md5(image_bytes).hexdigest()[:12]
    filename = f"materi_{h}.{ext}"
    filepath = os.path.join(IMAGES_DIR, filename)
    if not os.path.exists(filepath):
        with open(filepath, "wb") as f:
            f.write(image_bytes)
    return f"/storage/uploads/images/{filename}"


def _make_img_tag(src: str) -> str:
    return f'<img src="{src}" style="max-width:100%; height:auto; border-radius:8px; margin:12px 0; box-shadow: 0 2px 8px rgba(0,0,0,0.1);" alt="Gambar materi">'


# ============================================================================
# Utility: smart line joining for PDF blocks
# ============================================================================
def _smart_join_lines(lines: List[str]) -> str:
    if not lines:
        return ""
    if len(lines) == 1:
        return lines[0].strip()

    result_parts = []
    for i, line in enumerate(lines):
        stripped = line.strip()
        if not stripped:
            if result_parts and result_parts[-1] != "\n":
                result_parts.append("\n")
            continue

        is_list_item = bool(LIST_ITEM_RE.match(stripped))
        is_code_like = bool(CODE_LIKE_RE.match(stripped))

        if i == 0:
            result_parts.append(stripped)
            continue

        prev = result_parts[-1] if result_parts else ""
        prev_ends_sentence = prev.rstrip().endswith(('.', '!', '?', ':', ';'))
        starts_upper = stripped[0].isupper() if stripped else False
        starts_with_number = bool(re.match(r"^\d+[\.\)]", stripped))

        if is_list_item or is_code_like:
            result_parts.append("\n" + stripped)
        elif prev_ends_sentence and (starts_upper or starts_with_number):
            result_parts.append("\n" + stripped)
        else:
            if prev.rstrip().endswith('-'):
                result_parts[-1] = prev.rstrip()[:-1]
                result_parts.append(stripped)
            else:
                result_parts.append(" " + stripped)

    return "".join(result_parts).strip()


def _extract_formatted_text_from_page(page) -> str:
    blocks = page.get_text("blocks")
    paragraphs = []
    for block in blocks:
        block_type = block[6]
        if block_type != 0:
            continue
        raw_text = block[4]
        if not raw_text or not raw_text.strip():
            continue
        lines = raw_text.split('\n')
        merged = _smart_join_lines(lines)
        if merged.strip():
            paragraphs.append(merged.strip())
    return "\n".join(paragraphs)


def _extract_formatted_text_from_pages(doc, start_page: int, end_page: int, skip_pages: Optional[Set[int]] = None) -> str:
    page_texts = []
    for p in range(max(start_page, 0), min(end_page, doc.page_count)):
        if skip_pages and p in skip_pages:
            continue
        text = _extract_formatted_text_from_page(doc[p])
        if text.strip():
            page_texts.append(text)
    return "\n".join(page_texts)


# ============================================================================
# PDF image extraction
# ============================================================================
def _extract_images_from_pdf_page(doc, page_num: int) -> List[str]:
    img_tags = []
    try:
        page = doc[page_num]
        image_list = page.get_images(full=True)
        for img_info in image_list:
            xref = img_info[0]
            try:
                base_image = doc.extract_image(xref)
                if base_image and base_image.get("image"):
                    ext = base_image.get("ext", "png")
                    src = _save_image_bytes(base_image["image"], ext)
                    img_tags.append(_make_img_tag(src))
            except Exception:
                pass
    except Exception:
        pass
    return img_tags


# ============================================================================
# 1) DOCX -- baca heading + ekstrak gambar inline
# ============================================================================
def extract_from_docx(path: str) -> List[Segment]:
    from docx import Document

    doc = Document(path)
    segments: List[Segment] = []
    current: Optional[Segment] = None
    order = 0

    image_rels = {}
    for rel in doc.part.rels.values():
        if "image" in rel.reltype:
            try:
                image_rels[rel.rId] = rel.target_part.blob
            except Exception:
                pass

    for para in doc.paragraphs:
        style_name = (para.style.name or "").lower()
        text = para.text.strip()

        para_images = []
        try:
            if image_rels and ('blip' in para._element.xml or 'drawing' in para._element.xml):
                nsmap = {
                    'a': 'http://schemas.openxmlformats.org/drawingml/2006/main',
                    'r': 'http://schemas.openxmlformats.org/officeDocument/2006/relationships',
                }
                blips = para._element.findall('.//a:blip', nsmap)
                for blip in blips:
                    embed_id = blip.get(
                        '{http://schemas.openxmlformats.org/officeDocument/2006/relationships}embed'
                    )
                    if embed_id and embed_id in image_rels:
                        img_bytes = image_rels[embed_id]
                        ext = "png"
                        try:
                            rel_obj = doc.part.rels[embed_id]
                            ct = rel_obj.target_part.content_type or ""
                            if "jpeg" in ct or "jpg" in ct:
                                ext = "jpg"
                            elif "gif" in ct:
                                ext = "gif"
                            elif "bmp" in ct:
                                ext = "bmp"
                        except Exception:
                            pass
                        src = _save_image_bytes(img_bytes, ext)
                        para_images.append(_make_img_tag(src))
        except Exception:
            pass

        if "heading 1" in style_name:
            if is_non_material_section(text):
                current = None
                continue
            order += 1
            clean_t = clean_chapter_title(text)
            current = Segment(level="bab", title=clean_t, order=order, source="docx_heading")
            segments.append(current)
            if para_images and current:
                current.text += "\n".join(para_images) + "\n"
        elif "heading 2" in style_name:
            if is_non_material_section(text):
                current = None
                continue
            order += 1
            current = Segment(level="subbab", title=text, order=order, source="docx_heading")
            segments.append(current)
            if para_images and current:
                current.text += "\n".join(para_images) + "\n"
        else:
            if current is not None:
                if text:
                    current.text += (text + "\n")
                if para_images:
                    current.text += "\n".join(para_images) + "\n"

    return segments


# ============================================================================
# 2) PDF -- Multi-layer Table of Contents & Heading Segmentation
#    Lapis 1: Bookmark / Outline PDF (Electronic TOC metadata)
#    Lapis 2: Daftar Isi / Table of Contents fisik di halaman PDF
#    Lapis 3: Bold+Regex hybrid (dengan skip halaman Daftar Isi)
#    Lapis 4: Font-size heuristic (dengan skip halaman Daftar Isi)
#    Lapis 5: Regex fallback pada plain text
# ============================================================================
def extract_from_pdf(path: str) -> List[Segment]:
    import fitz

    doc = fitz.open(path)

    # --- Lapis 1: bookmark / outline PDF metadata ---
    toc = doc.get_toc()
    if toc:
        bookmark_segments = _segments_from_pdf_bookmark(doc, toc)
        if bookmark_segments:
            return bookmark_segments

    # --- Lapis 2: Daftar Isi (Table of Contents) cetak pada halaman PDF ---
    printed_toc_segments = _segments_from_pdf_printed_toc(doc)
    if printed_toc_segments:
        return printed_toc_segments

    # Temukan halaman Daftar Isi fisik (jika ada) untuk dilewati pada Lapis 3 & 4
    toc_pages = set(_find_printed_toc_pages(doc))

    # --- Lapis 3: Bold+Regex hybrid (Akurat untuk dokumen akademik Indonesia) ---
    bold_segments = _segments_from_pdf_bold_regex(doc, skip_pages=toc_pages)
    if bold_segments:
        return bold_segments

    # --- Lapis 4: Font-size heuristic (Heading font lebih besar) ---
    font_segments = _segments_from_pdf_font_heuristic(doc, skip_pages=toc_pages)
    if font_segments:
        return font_segments

    # --- Lapis 5: Regex fallback pada plain text ---
    full_text = _extract_formatted_text_from_pages(doc, 0, doc.page_count, skip_pages=toc_pages)
    return _segments_from_regex(full_text)


def _segments_from_pdf_bookmark(doc, toc) -> List[Segment]:
    """
    Segmentasi via PDF bookmark/TOC metadata.
    Memfilter entri non-materi dan mengekstrak materi per Bab/Subbab secara presisi.
    """
    raw_entries = []
    for i, (level, title, page_num) in enumerate(toc):
        cleaned_title = title.strip()
        if not cleaned_title or is_non_material_section(cleaned_title):
            continue
        seg_level = "bab" if (level == 1 or PDF_BAB_RE.search(cleaned_title)) else "subbab"
        raw_entries.append((seg_level, cleaned_title, page_num))

    if not raw_entries:
        return []

    segments: List[Segment] = []
    order = 0
    for i, (seg_level, title, page_num) in enumerate(raw_entries):
        start_page = max(0, page_num - 1)
        if i + 1 < len(raw_entries):
            next_pno = raw_entries[i + 1][2] - 1
            end_page = next_pno if next_pno > start_page else (start_page + 1)
        else:
            end_page = doc.page_count

        formatted_text = _extract_formatted_text_from_pages(doc, start_page, end_page)
        img_chunks = []
        for p in range(start_page, min(end_page, doc.page_count)):
            img_chunks.extend(_extract_images_from_pdf_page(doc, p))

        content = formatted_text
        if img_chunks:
            content += "\n" + "\n".join(img_chunks)

        order += 1
        clean_t = clean_chapter_title(title) if seg_level == "bab" else title
        segments.append(Segment(
            level=seg_level,
            title=clean_t,
            text=content,
            order=order,
            source="pdf_bookmark"
        ))

    return segments


def _find_printed_toc_pages(doc) -> List[int]:
    """
    Mencari rentang halaman yang memuat Daftar Isi / Table of Contents fisik di dalam PDF.
    Mengembalikan list indeks halaman (0-based) yang merupakan halaman Daftar Isi.
    """
    TOC_START_RE = re.compile(
        r"^\s*(?:daftar\s+isi|table\s+of\s+contents|contents|daftar\s+konten|kandungan)\b",
        re.IGNORECASE | re.MULTILINE
    )
    TOC_LINE_RE = re.compile(
        r"^(.*?)(?:[\.\s\t_…·]{2,})(\d+|[ivxlcdm]+)\s*$",
        re.IGNORECASE
    )

    start_pno = None
    max_scan = min(25, doc.page_count)
    for pno in range(max_scan):
        text = doc[pno].get_text()
        if TOC_START_RE.search(text):
            start_pno = pno
            break

    if start_pno is None:
        for pno in range(max_scan):
            lines = [l.strip() for l in doc[pno].get_text().splitlines() if l.strip()]
            toc_matches = [l for l in lines if TOC_LINE_RE.match(l)]
            if len(toc_matches) >= 5 and len(lines) > 0 and (len(toc_matches) / len(lines)) >= 0.4:
                start_pno = pno
                break

    if start_pno is None:
        return []

    toc_pages = [start_pno]
    for pno in range(start_pno + 1, min(start_pno + 15, doc.page_count)):
        lines = [l.strip() for l in doc[pno].get_text().splitlines() if l.strip()]
        toc_matches = [l for l in lines if TOC_LINE_RE.match(l)]
        if len(toc_matches) >= 3 or (len(lines) > 0 and (len(toc_matches) / len(lines)) >= 0.35):
            toc_pages.append(pno)
        else:
            break

    return toc_pages


def _parse_printed_toc(doc, toc_pages: List[int]) -> List[dict]:
    """
    Mengekstrak dan mem-parsing setiap entri judul dan nomor halaman dari halaman Daftar Isi.
    Menghilangkan entri non-materi seperti Halaman Judul, Kata Pengantar, Daftar Gambar, dll.
    """
    TOC_LINE_RE = re.compile(
        r"^(.*?)(?:[\.\s\t_…·]{2,})(\d+|[ivxlcdm]+)\s*$",
        re.IGNORECASE
    )
    BAB_START_RE = re.compile(
        r"^(?:BAB\s+[IVXLCDM\d]+|CHAPTER\s+\d+|MODUL\s+\d+|BAGIAN\s+[IVXLCDM\d]+|\d+\.\s+[A-Z])",
        re.IGNORECASE
    )
    SUBBAB_NUM_RE = re.compile(
        r"^\d+\.\d+"
    )
    LETTER_SUBBAB_RE = re.compile(
        r"^[A-Z]\.\s+"
    )

    raw_entries = []
    for pno in toc_pages:
        blocks = doc[pno].get_text("blocks")
        for b in blocks:
            b_text = b[4].strip()
            if not b_text:
                continue
            lines = [l.strip() for l in b_text.splitlines() if l.strip()]
            i = 0
            while i < len(lines):
                line = lines[i]
                # Tangani baris nomor terpisah, contoh "1." di baris 1 dan "JUDUL ... 1" di baris 2
                if re.match(r"^\d+\.$", line) and i + 1 < len(lines):
                    line = line + " " + lines[i+1]
                    i += 2
                elif re.match(r"^(?:BAB|CHAPTER|MODUL)\s+[IVXLCDM\d]+$", line, re.IGNORECASE) and i + 1 < len(lines):
                    line = line + " " + lines[i+1]
                    i += 2
                else:
                    i += 1

                m = TOC_LINE_RE.match(line)
                if m:
                    raw_title = m.group(1).strip()
                    page_str = m.group(2).strip()
                    raw_title = re.sub(r"[\.\s_…·]+$", "", raw_title).strip()
                    if raw_title:
                        raw_entries.append((raw_title, page_str))

    material_entries = []
    for title, page_str in raw_entries:
        if is_non_material_section(title):
            continue
        # Skip halaman angka romawi (halaman pendahuluan/daftar isi)
        if re.match(r"^[ivxlcdm]+$", page_str, re.IGNORECASE):
            continue
        if not page_str.isdigit():
            continue

        printed_page = int(page_str)
        if BAB_START_RE.match(title):
            level = "bab"
        elif SUBBAB_NUM_RE.match(title) or LETTER_SUBBAB_RE.match(title):
            level = "subbab"
        else:
            # Jika sudah ada entri bab sebelumnya, jadikan subbab
            level = "subbab" if material_entries else "bab"

        material_entries.append({
            "level": level,
            "title": title,
            "printed_page": printed_page
        })

    return material_entries


def _segments_from_pdf_printed_toc(doc) -> List[Segment]:
    """
    Segmentasi materi berdasarkan Daftar Isi (Table of Contents) cetak yang ada di halaman PDF.
    Mengekstrak judul Bab & Subbab beserta isi materinya, TANPA memasukkan halaman Daftar Isi
    maupun bagian pendahuluan non-materi ke dalam materi yang ditampilkan.
    """
    toc_pages = _find_printed_toc_pages(doc)
    if not toc_pages:
        return []

    material_entries = _parse_printed_toc(doc, toc_pages)
    if not material_entries:
        return []

    # Hitung offset halaman antara nomor di Daftar Isi dengan indeks PDF (0-based)
    first_printed_page = material_entries[0]["printed_page"]
    first_title = material_entries[0]["title"]
    first_clean = re.sub(r"^(?:BAB\s+[IVXLCDM\d]+[\s:.\-]*|\d+[\.\d]*\s*)", "", first_title, flags=re.IGNORECASE).strip()

    pdf_offset = None
    search_start = toc_pages[-1] + 1
    # Cari kemunculan judul materi pertama pada halaman setelah Daftar Isi
    for pno in range(search_start, min(search_start + 25, doc.page_count)):
        p_text = doc[pno].get_text().lower()
        if first_clean and len(first_clean) >= 3 and first_clean.lower() in p_text:
            pdf_offset = pno - (first_printed_page - 1)
            break

    if pdf_offset is None:
        pdf_offset = max(0, search_start - (first_printed_page - 1))

    for entry in material_entries:
        estimated_pno = max(toc_pages[-1] + 1, min(doc.page_count - 1, (entry["printed_page"] - 1) + pdf_offset))
        entry["pdf_start_page"] = estimated_pno

    segments: List[Segment] = []
    order = 0
    for i, entry in enumerate(material_entries):
        start_p = entry["pdf_start_page"]
        if i + 1 < len(material_entries):
            next_start = material_entries[i + 1]["pdf_start_page"]
            end_p = next_start if next_start > start_p else (start_p + 1)
        else:
            end_p = doc.page_count

        formatted_text = _extract_formatted_text_from_pages(doc, start_p, end_p)
        img_chunks = []
        for p in range(max(start_p, 0), min(end_p, doc.page_count)):
            img_chunks.extend(_extract_images_from_pdf_page(doc, p))

        content = formatted_text
        if img_chunks:
            content += "\n" + "\n".join(img_chunks)

        order += 1
        clean_t = clean_chapter_title(entry["title"]) if entry["level"] == "bab" else entry["title"]
        segments.append(Segment(
            level=entry["level"],
            title=clean_t,
            text=content,
            order=order,
            source="pdf_printed_toc"
        ))

    return segments


def _segments_from_pdf_bold_regex(doc, skip_pages: Optional[Set[int]] = None) -> List[Segment]:
    """
    Fallback 1: Deteksi heading Bab/Subbab via font BOLD + pola penomoran regex.
    Dijalankan jika tidak ada bookmark maupun Daftar Isi fisik yang terdeteksi.
    Halaman Daftar Isi (jika ada) dilewati agar tidak menghasilkan heading semu.
    """
    content_items = []
    HEADER_RATIO = 0.08
    FOOTER_RATIO = 0.95

    for page_no in range(doc.page_count):
        if skip_pages and page_no in skip_pages:
            continue

        page = doc[page_no]
        page_height = page.rect.height
        header_y = page_height * HEADER_RATIO
        footer_y = page_height * FOOTER_RATIO

        page_dict = page.get_text("dict")

        for block in page_dict.get("blocks", []):
            block_type = block.get("type", 0)
            block_y0 = block.get("bbox", [0, 0, 0, 0])[1]

            if block_y0 < header_y or block_y0 > footer_y:
                continue

            if block_type == 1:
                continue

            if block_type != 0:
                continue

            block_lines = []
            block_has_bold_heading = False
            heading_text = None
            heading_type = None

            for line in block.get("lines", []):
                line_text_parts = []
                line_is_bold = False
                for span in line.get("spans", []):
                    text = span.get("text", "")
                    if not text.strip():
                        continue
                    flags = span.get("flags", 0)
                    is_bold = 'bold' in span.get('font', '').lower() or bool(flags & (1 << 4))
                    line_text_parts.append(text)
                    if is_bold:
                        line_is_bold = True

                full_line = "".join(line_text_parts).strip()
                if not full_line:
                    continue

                if line_is_bold and not block_has_bold_heading:
                    if PDF_BAB_RE.match(full_line):
                        heading_text = full_line
                        heading_type = "heading_bab"
                        block_has_bold_heading = True
                        continue
                    elif PDF_SUBBAB_RE.match(full_line):
                        heading_text = full_line
                        heading_type = "heading_subbab"
                        block_has_bold_heading = True
                        continue

                block_lines.append(full_line)

            if heading_text and heading_type:
                content_items.append((page_no, heading_type, heading_text))

            if block_lines:
                joined = _smart_join_lines(block_lines)
                if joined.strip():
                    content_items.append((page_no, "body_text", joined.strip()))

        page_images = _extract_images_from_pdf_page(doc, page_no)
        for img_tag in page_images:
            content_items.append((page_no, "image", img_tag))

    bab_count = sum(1 for _, t, _ in content_items if t == "heading_bab")
    subbab_count = sum(1 for _, t, _ in content_items if t == "heading_subbab")

    if bab_count == 0 and subbab_count == 0:
        return []

    segments: List[Segment] = []
    current: Optional[Segment] = None
    order = 0

    for page_no, content_type, data in content_items:
        if content_type == "heading_bab":
            if is_non_material_section(data):
                current = None
                continue
            order += 1
            clean_t = clean_chapter_title(data)
            current = Segment(level="bab", title=clean_t, order=order,
                              source="pdf_bold_regex")
            segments.append(current)
        elif content_type == "heading_subbab":
            if is_non_material_section(data):
                current = None
                continue
            order += 1
            current = Segment(level="subbab", title=data, order=order,
                              source="pdf_bold_regex")
            segments.append(current)
        elif content_type == "body_text":
            if current is not None:
                current.text += data + "\n"
        elif content_type == "image":
            if current is not None:
                current.text += data + "\n"

    return segments


def _segments_from_pdf_font_heuristic(doc, skip_pages: Optional[Set[int]] = None) -> List[Segment]:
    """
    Fallback 2: Heading dideteksi berdasarkan font size yang lebih besar dari body text.
    """
    font_sizes = []
    block_infos = []

    HEADER_RATIO = 0.08
    FOOTER_RATIO = 0.95

    for page_no in range(doc.page_count):
        if skip_pages and page_no in skip_pages:
            continue

        page = doc[page_no]
        page_height = page.rect.height
        header_y = page_height * HEADER_RATIO
        footer_y = page_height * FOOTER_RATIO

        page_dict = page.get_text("dict")
        for block in page_dict.get("blocks", []):
            if block.get("type", 0) != 0:
                continue
            block_y0 = block.get("bbox", [0, 0, 0, 0])[1]
            if block_y0 < header_y or block_y0 > footer_y:
                continue

            block_spans = []
            block_sizes = []
            for line in block.get("lines", []):
                line_parts = []
                for span in line.get("spans", []):
                    text = span.get("text", "")
                    if text.strip():
                        size = round(span["size"], 1)
                        font_sizes.append(size)
                        block_sizes.append(size)
                        line_parts.append(text)
                if line_parts:
                    block_spans.append("".join(line_parts))

            if block_spans and block_sizes:
                size_counter = Counter(block_sizes)
                dominant_size = size_counter.most_common(1)[0][0]
                block_text = _smart_join_lines(block_spans)
                block_infos.append((page_no, dominant_size, block_text))

    if not font_sizes:
        return []

    size_freq = Counter(font_sizes)
    body_size = size_freq.most_common(1)[0][0]
    heading_sizes = sorted(
        [s for s in size_freq if s > body_size and size_freq[s] >= 3],
        reverse=True
    )

    if not heading_sizes:
        return []

    bab_size = heading_sizes[0]
    subbab_size = heading_sizes[1] if len(heading_sizes) > 1 else None

    segments: List[Segment] = []
    current: Optional[Segment] = None
    order = 0

    for page_no, dominant_size, block_text in block_infos:
        if not block_text.strip():
            continue
        if dominant_size == bab_size:
            if is_non_material_section(block_text):
                current = None
                continue
            order += 1
            clean_t = clean_chapter_title(block_text.strip())
            current = Segment(level="bab", title=clean_t,
                              order=order, source="pdf_font_heuristic")
            segments.append(current)
        elif subbab_size is not None and dominant_size == subbab_size:
            if is_non_material_section(block_text):
                current = None
                continue
            order += 1
            current = Segment(level="subbab", title=block_text.strip(),
                              order=order, source="pdf_font_heuristic")
            segments.append(current)
        else:
            if current is not None:
                current.text += block_text.strip() + "\n"

    return segments


# ============================================================================
# 3) TXT / Fallback Regex
# ============================================================================
def extract_from_txt(path: str) -> List[Segment]:
    with open(path, "r", encoding="utf-8", errors="ignore") as f:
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
            if current is not None and current.text and not current.text.endswith("\n\n"):
                current.text += "\n"
            continue

        bab_match = BAB_PATTERN.match(stripped)
        subbab_match = SUBBAB_PATTERN.match(stripped)

        if bab_match:
            title = (bab_match.group(1) + " " + bab_match.group(2)).strip()
            if is_non_material_section(title):
                current = None
                continue
            order += 1
            clean_t = clean_chapter_title(title)
            current = Segment(level="bab", title=clean_t, order=order, source="regex")
            segments.append(current)
        elif subbab_match:
            title = stripped
            if is_non_material_section(title):
                current = None
                continue
            order += 1
            current = Segment(level="subbab", title=title, order=order, source="regex")
            segments.append(current)
        else:
            if current is not None:
                current.text += (stripped + "\n")

    return segments


# ============================================================================
# Entry Point
# ============================================================================
def extract_structure(path: str) -> List[Segment]:
    ext = path.lower().rsplit(".", 1)[-1]
    if ext == "docx":
        segments = extract_from_docx(path)
    elif ext == "pdf":
        segments = extract_from_pdf(path)
    elif ext in ["txt", "md"]:
        segments = extract_from_txt(path)
    else:
        raise ValueError(f"Format file tidak didukung: .{ext}. Hanya file PDF (.pdf), Word (.docx), dan Teks (.txt) yang didukung.")

    filtered_segments: List[Segment] = []
    order = 0
    for seg in segments:
        if is_non_material_section(seg.title):
            continue
        order += 1
        seg.order = order
        if seg.level == "bab":
            seg.title = clean_chapter_title(seg.title)
        seg.text = re.sub(r"\n{3,}", "\n\n", seg.text).strip()
        filtered_segments.append(seg)

    return filtered_segments


def group_into_bab_subbab(segments: List[Segment]) -> dict:
    structure = {}
    current_bab = None

    for seg in segments:
        if is_non_material_section(seg.title):
            continue
        if seg.level == "bab":
            current_bab = seg.title
            structure[current_bab] = {"text": seg.text, "subbab": []}
        elif seg.level == "subbab":
            if current_bab is None:
                current_bab = "Bab 1: Materi Utama"
                structure[current_bab] = {"text": "", "subbab": []}
            structure[current_bab]["subbab"].append({"title": seg.title, "text": seg.text})

    return structure


def save_structure_json(structure: dict, output_path: str) -> None:
    import json
    os.makedirs(os.path.dirname(output_path) or ".", exist_ok=True)
    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(structure, f, ensure_ascii=False, indent=2)
