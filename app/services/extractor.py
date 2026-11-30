import os
import re

def clean_extracted_text(text: str) -> str:
    """
    Pembersihan teks ringan (NFR-01B / FR-16):
    Menghapus header/footer berulang, nomor halaman, dan whitespace berlebih
    TANPA stopword removal atau normalisasi agresif agar teks tetap utuh untuk dibaca mahasiswa.
    """
    if not text:
        return ""
    
    # Clean page number patterns like "Page 1 of 10" or "Halaman 1"
    cleaned = re.sub(r'(?i)(page|halaman)\s+\d+(\s+(of|dari)\s+\d+)?', '', text)
    # Replace multiple empty newlines with double newline
    cleaned = re.sub(r'\n\s*\n', '\n\n', cleaned)
    # Replace multiple horizontal spaces with single space
    cleaned = re.sub(r'[ \t]+', ' ', cleaned)
    return cleaned.strip()

def extract_text_from_file(file_path: str) -> str:
    """
    Ekstraksi teks non-AI (FR-15) dari PDF, DOCX, atau TXT.
    """
    if not os.path.exists(file_path):
        raise FileNotFoundError(f"File not found: {file_path}")

    ext = os.path.splitext(file_path)[1].lower()
    raw_text = ""

    if ext == ".docx":
        try:
            import docx
            doc = docx.Document(file_path)
            paragraphs = [p.text for p in doc.paragraphs if p.text]
            raw_text = "\n".join(paragraphs)
        except Exception as e:
            raise RuntimeError(f"Gagal membaca berkas DOCX: {e}")

    elif ext == ".pdf":
        # Try pdfplumber first
        try:
            import pdfplumber
            pages_text = []
            with pdfplumber.open(file_path) as pdf:
                for page in pdf.pages:
                    p_text = page.extract_text()
                    if p_text:
                        pages_text.append(p_text)
            raw_text = "\n\n".join(pages_text)
        except Exception:
            # Fallback to PyPDF / PyMuPDF if pdfplumber fails
            try:
                import pypdf
                reader = pypdf.PdfReader(file_path)
                pages_text = [page.extract_text() for page in reader.pages if page.extract_text()]
                raw_text = "\n\n".join(pages_text)
            except Exception as e:
                raise RuntimeError(f"Gagal membaca berkas PDF: {e}")

    elif ext in [".txt", ".md"]:
        try:
            with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
                raw_text = f.read()
        except Exception as e:
            raise RuntimeError(f"Gagal membaca berkas teks: {e}")
    else:
        raise ValueError(f"Format file '{ext}' tidak didukung. Harap unggah PDF, DOCX, atau TXT.")

    return clean_extracted_text(raw_text)
