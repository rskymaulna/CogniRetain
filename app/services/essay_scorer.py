import os
import json
import time
import threading
import numpy as np

# ===== IMPORT BERAT: dilakukan 1x di module level =====
# Bottleneck utama adalah import library (47.5s pada mesin ini)
# Jika dipindahkan ke sini, biaya import terjadi saat app startup,
# bukan saat fungsi pertama kali dipanggil.
print("[IndoBERT] Mengimpor library torch + transformers (proses ini memakan waktu ~30-50 detik)...", flush=True)
_import_t0 = time.time()
try:
    import torch
    # Tingkatkan jumlah thread CPU (default hanya 2, sangat lambat)
    _cpu_count = os.cpu_count() or 4
    torch.set_num_threads(max(4, _cpu_count))
    torch.set_num_interop_threads(max(2, _cpu_count // 2))
    from sentence_transformers import SentenceTransformer
    _LIBS_AVAILABLE = True
    print(f"[IndoBERT] Library berhasil dimuat ({time.time() - _import_t0:.1f}s) | torch threads: {torch.get_num_threads()}", flush=True)
except ImportError as e:
    _LIBS_AVAILABLE = False
    print(f"[IndoBERT] Library tidak tersedia: {e}", flush=True)

# Hitung path absolut direktori utama proyek (2 tingkat di atas app/services/)
BASE_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
DEFAULT_MODEL_PATH = os.path.join(BASE_DIR, "models", "indobert-adaptive-lms-v2")

MODEL_PATH = os.getenv("EMBEDDING_MODEL_PATH", DEFAULT_MODEL_PATH)

_model = None
_model_lock = threading.Lock()
_embedding_count = 0


class TransformerEmbeddingWrapper:
    def __init__(self, tokenizer, model):
        self.tokenizer = tokenizer
        self.model = model

    def encode(self, sentences, convert_to_numpy=True, **kwargs):
        import torch
        if isinstance(sentences, str):
            sentences_list = [sentences]
            single_input = True
        else:
            sentences_list = sentences
            single_input = False

        inputs = self.tokenizer(sentences_list, padding=True, truncation=True, max_length=512, return_tensors="pt")
        with torch.no_grad():
            outputs = self.model(**inputs)
            attention_mask = inputs['attention_mask'].unsqueeze(-1)
            token_embeddings = outputs[0]
            sum_embeddings = torch.sum(token_embeddings * attention_mask, 1)
            sum_mask = torch.clamp(attention_mask.sum(1), min=1e-9)
            embeddings = (sum_embeddings / sum_mask).cpu().numpy()

        return embeddings[0] if single_input else embeddings


def init_embedding_model():
    """
    Memuat model secara terpisah dan memaksakan mode offline/lokal
    agar tidak tertahan oleh pemeriksaan jaringan ke Hugging Face Hub.
    """
    global _model
    if _model is not None:
        return _model

    with _model_lock:
        if _model is not None:
            return _model

        print(f"\n{'='*60}", flush=True)
        print(f"[IndoBERT] Memuat model embedding dari storage lokal...", flush=True)
        print(f"[IndoBERT]    Path: {MODEL_PATH}", flush=True)
        t0 = time.time()

        # 1. Coba muat model lokal via SentenceTransformer
        if os.path.exists(MODEL_PATH) and _LIBS_AVAILABLE:
            try:
                _model = SentenceTransformer(MODEL_PATH)
                elapsed = time.time() - t0
                print(f"[IndoBERT] Model lokal (SentenceTransformer) berhasil dimuat ({elapsed:.2f}s)", flush=True)
                # JIT Warmup: encode dummy agar PyTorch compile graph sekarang, bukan saat Commit pertama
                print(f"[IndoBERT] Menjalankan JIT warmup encode...", flush=True)
                t_warmup = time.time()
                _model.encode("warmup dummy text", convert_to_numpy=True)
                print(f"[IndoBERT] JIT warmup selesai ({time.time() - t_warmup:.2f}s)", flush=True)
                print(f"[IndoBERT] Model SIAP PAKAI!", flush=True)
                print(f"{'='*60}\n", flush=True)
                return _model
            except BaseException as e:
                print(f"[IndoBERT] SentenceTransformer lokal gagal: {type(e).__name__}: {e}", flush=True)

            # 2. Coba muat model lokal via AutoTokenizer + AutoModel (Transformers Native)
            try:
                print(f"[IndoBERT] Mencoba memuat via Transformers AutoModel...", flush=True)
                from transformers import AutoTokenizer, AutoModel
                tokenizer = AutoTokenizer.from_pretrained(MODEL_PATH)
                model = AutoModel.from_pretrained(MODEL_PATH)
                _model = TransformerEmbeddingWrapper(tokenizer, model)
                elapsed = time.time() - t0
                print(f"[IndoBERT] Model lokal (AutoModel) berhasil dimuat ({elapsed:.2f}s)", flush=True)
                # JIT Warmup
                _model.encode("warmup dummy text", convert_to_numpy=True)
                print(f"[IndoBERT] Model SIAP PAKAI!", flush=True)
                print(f"{'='*60}\n", flush=True)
                return _model
            except BaseException as e:
                print(f"[IndoBERT] AutoModel lokal gagal: {type(e).__name__}: {e}", flush=True)

        # 3. Fallback remote hub jika folder lokal gagal
        if _LIBS_AVAILABLE:
            try:
                print(f"[IndoBERT] Fallback: Memuat model dari Remote Hub...", flush=True)
                _model = SentenceTransformer("paraphrase-multilingual-MiniLM-L12-v2")
                elapsed = time.time() - t0
                print(f"[IndoBERT] Model fallback berhasil dimuat ({elapsed:.2f}s)", flush=True)
                print(f"{'='*60}\n", flush=True)
                return _model
            except BaseException as e:
                print(f"[IndoBERT] Fallback juga gagal: {type(e).__name__}: {e}", flush=True)

        _model = "FALLBACK"
        elapsed = time.time() - t0
        print(f"[IndoBERT] Semua model transformer gagal dimuat.", flush=True)
        print(f"[IndoBERT] Menggunakan pseudo-embedding mode ({elapsed:.2f}s)", flush=True)
        print(f"{'='*60}\n", flush=True)
        return _model


def get_embedding_model():
    """
    Mengembalikan instance model yang sudah dimuat di RAM.
    """
    global _model
    if _model is None:
        return init_embedding_model()
    return _model


def compute_text_embedding(text: str) -> list[float]:
    """
    Menghasilkan vektor embedding untuk teks kunci jawaban atau jawaban mahasiswa.
    """
    global _embedding_count
    _embedding_count += 1
    preview = text[:60].replace('\n', ' ') + ('...' if len(text) > 60 else '')
    t0 = time.time()

    model = get_embedding_model()
    if model != "FALLBACK":
        try:
            vector = model.encode(text, convert_to_numpy=True)
            elapsed = time.time() - t0
            print(f"[IndoBERT] Embedding #{_embedding_count}: \"{preview}\" ({elapsed:.3f}s, dim={len(vector)})")
            return vector.tolist()
        except Exception as e:
            print(f"[IndoBERT] Embedding #{_embedding_count} gagal: {e}")

    # Simple deterministic pseudo-embedding jika transformer model gagal
    words = set(text.lower().split())
    vec = [float(hash(w) % 100) / 100.0 for w in words]
    if not vec:
        vec = [0.0] * 384
    while len(vec) < 384:
        vec.append(0.0)
    elapsed = time.time() - t0
    print(f"[IndoBERT] Embedding #{_embedding_count} pseudo-fallback ({elapsed:.3f}s, dim=384)")
    return vec[:384]


def compute_text_embeddings_batch(texts: list[str]) -> list[list[float]]:
    """
    Menghasilkan vektor embedding secara batch sekaligus untuk banyak teks.
    """
    if not texts:
        return []
    print(f"[IndoBERT] Batch Embedding untuk {len(texts)} teks esai sekaligus...")
    t0 = time.time()
    model = get_embedding_model()
    if model != "FALLBACK":
        try:
            vectors = model.encode(texts, convert_to_numpy=True)
            elapsed = time.time() - t0
            print(f"[IndoBERT] Batch Embedding ({len(texts)} teks) selesai ({elapsed:.3f}s)")
            return [v.tolist() for v in vectors]
        except Exception as e:
            print(f"[IndoBERT] Batch Embedding gagal: {e}")

    return [compute_text_embedding(t) for t in texts]


def calculate_cosine_similarity(vec_a: list[float], vec_b: list[float]) -> float:
    """
    Formula Cosine Similarity:
    similarity(A, B) = (A . B) / (||A|| x ||B||)
    """
    a = np.array(vec_a, dtype=np.float32)
    b = np.array(vec_b, dtype=np.float32)

    norm_a = np.linalg.norm(a)
    norm_b = np.linalg.norm(b)

    if norm_a == 0 or norm_b == 0:
        return 0.0

    dot_product = np.dot(a, b)
    sim = float(dot_product / (norm_a * norm_b))
    return max(0.0, min(1.0, sim))


INDONESIAN_STOPWORDS = {
    "yang", "dan", "di", "ke", "dari", "ini", "itu", "dengan", "untuk",
    "pada", "adalah", "merupakan", "menjadi", "kita", "kami", "saya",
    "akan", "juga", "atau", "karena", "oleh", "dalam", "sebagai",
    "dapat", "tidak", "bisa", "telah", "sudah", "belum", "masih",
    "hanya", "saja", "agar", "supaya", "jika", "maka", "namun",
    "tetapi", "sehingga", "serta", "antara", "terhadap", "tersebut",
    "para", "suatu", "sebuah", "yaitu", "ialah", "disebut", "secara",
    "berbagai", "beberapa", "setiap", "semua", "seluruh", "banyak",
    "lebih", "sangat", "sama", "seperti", "melalui", "berupa",
    "terdiri", "meliputi", "yakni", "bahwa", "apabila", "ketika",
    "saat", "selama", "sebelum", "sesudah", "setelah", "kemudian",
    "lalu", "namun", "meskipun", "walaupun", "sehingga", "akibat",
    "guna", "demi", "bagi", "atas", "bawah", "antar", "hingga",
    "sampai", "mulai", "sejak", "kapan", "mengapa", "bagaimana",
    "dimana", "siapa", "apa", "mana", "kenapa", "nya", "pun", "lah",
    "kah", "punya", "milik", "adanya", "berada", "terdapat",
    "misalnya", "contohnya", "misal", "diantaranya"
}


def grade_essay_answer(
    student_answer: str,
    answer_key: str,
    answer_embedding_json: str = None,
    threshold: float = 0.60
) -> tuple[float, bool]:
    """
    Menilai jawaban esai mahasiswa menggunakan IndoBERT Semantic Embedding + Content Keyword Overlap.
    Dikalibrasi untuk mengeliminasi 'baseline similarity floor' pada transformer models.
    Mengembalikan tuple: (final_score, is_correct) di mana final_score bernilai 0.0 - 1.0.
    """
    cleaned_student = student_answer.strip() if student_answer else ""
    if not cleaned_student:
        return 0.0, False

    student_tokens = [w.strip(".,;:!?\"'()[]{}") for w in cleaned_student.lower().split() if len(w.strip(".,;:!?\"'()[]{}")) >= 2]
    content_student_words = set(student_tokens) - INDONESIAN_STOPWORDS

    # Jika jawaban mahasiswa tidak memiliki kata konten bermakna
    if len(content_student_words) == 0:
        return 0.0, False

    # 1. Hitung Semantic Cosine Similarity via Embedding
    if answer_embedding_json:
        try:
            key_vec = json.loads(answer_embedding_json)
        except Exception:
            key_vec = compute_text_embedding(answer_key)
    else:
        key_vec = compute_text_embedding(answer_key)

    student_vec = compute_text_embedding(cleaned_student)
    raw_sim = calculate_cosine_similarity(key_vec, student_vec)

    # 2. Kalibrasi Semantic Similarity Floor:
    # Pada dense transformer model (IndoBERT/MiniLM), baseline kemiripan antar teks bahasa Indonesia berkisar ~0.45.
    # Nilai di bawah 0.45 dianggap tidak relevan (0.0). Nilai di atas 0.85 dianggap sangat akurat (1.0).
    FLOOR = 0.45
    CEIL = 0.85
    if raw_sim <= FLOOR:
        calibrated_sim = 0.0
    elif raw_sim >= CEIL:
        calibrated_sim = 1.0
    else:
        calibrated_sim = (raw_sim - FLOOR) / (CEIL - FLOOR)

    # 3. Hitung Content Keyword & Terminology Overlap (tanpa stopword)
    key_tokens = [w.strip(".,;:!?\"'()[]{}") for w in answer_key.lower().split() if len(w.strip(".,;:!?\"'()[]{}")) >= 2]
    content_key_words = set(key_tokens) - INDONESIAN_STOPWORDS
    
    keyword_overlap = 0.0
    if content_key_words:
        overlap_count = len(content_student_words.intersection(content_key_words))
        keyword_overlap = min(1.0, overlap_count / float(max(1, len(content_key_words))))

    # 4. Kombinasi Nilai: 65% Semantic Similarity + 35% Keyword Overlap
    final_score = (0.65 * calibrated_sim) + (0.35 * keyword_overlap)
    
    # Jika semantic similarity parafrase sangat tinggi
    if calibrated_sim >= 0.85:
        final_score = max(final_score, calibrated_sim)

    final_score = max(0.0, min(1.0, final_score))
    is_correct = bool(final_score >= threshold)

    return round(final_score, 4), is_correct