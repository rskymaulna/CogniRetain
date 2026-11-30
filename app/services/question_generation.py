"""
question_generation.py
======================
Generasi soal PG & Esai lokal dari content_text hasil segmentasi
menggunakan KeyBERT dan SentenceTransformer (paraphrase-multilingual-MiniLM-L12-v2).

Fitur:
1. Ekstraksi Kata Kunci: KeyBERT dengan daftar stopword Bahasa Indonesia lengkap.
2. Validasi Konteks: Keyphrase divalidasi muncul utuh di dalam satu kalimat.
3. Soal Pilihan Ganda (PG): Cloze deletion dengan distractor semantik berbasis Cosine Similarity.
4. Soal Esai: Template berjenjang berbasis keyword & sentence extraction dengan jawaban ideal akurat.
5. Deduplikasi Cerdas: Mencegah konsep atau kalimat jawaban ideal yang berulang.
"""

import os
import re
import random
import time
import threading
from dataclasses import dataclass, field
from typing import List, Dict, Optional

# Kuantitas soal per level segmen -- Subbab (4 PG, 1 Esai), Modul (10 PG, 5 Esai)
SEGMENT_QUOTA = {
    "subbab": {"pg": 4, "essay": 1},
    "modul":  {"pg": 10, "essay": 5},
    "subchapter": {"pg": 4, "essay": 1},
    "module":     {"pg": 10, "essay": 5},
}

DEFINITIONAL_PATTERNS = [
    r"\badalah\b", r"\bmerupakan\b", r"\bdisebut\b", r"\byaitu\b", r"\bialah\b",
]
DEFINITIONAL_RE = re.compile("|".join(DEFINITIONAL_PATTERNS), re.IGNORECASE)

# FIX #2: daftar stopword Bahasa Indonesia untuk KeyBERT -- tanpa ini
# kata fungsi (dengan, yang, kita, adalah, dst) ikut jadi "keyword"
# dan merusak gramatikalitas cloze/distractor.
INDONESIAN_STOPWORDS = [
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
    "misalnya", "contohnya", "misal", "diantaranya",
]


BASE_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

_generator_instance = None
_generator_lock = threading.Lock()


@dataclass
class PGQuestion:
    question_text: str
    options: List[str]
    correct_option: str
    source_sentence: str


@dataclass
class EssayQuestion:
    question_text: str
    answer_key: str
    keywords_used: List[str]


class LightweightQuestionGenerator:

    def __init__(self, embedding_model_name: str = "paraphrase-multilingual-MiniLM-L12-v2"):
        from sentence_transformers import SentenceTransformer
        from keybert import KeyBERT

        print("[QuestionGen] Memuat model embedding untuk KeyBERT...", flush=True)
        _t0 = time.time()
        self.embedder = SentenceTransformer(embedding_model_name)
        self.kw_model = KeyBERT(model=self.embedder)
        print(f"[QuestionGen] Embedding model dimuat ({time.time() - _t0:.1f}s)", flush=True)

    # -----------------------------------------------------------------
    # Util dasar
    # -----------------------------------------------------------------
    @staticmethod
    def split_sentences(text: str) -> List[str]:
        # FIX #6: subheading nempel (lihat komentar sebelumnya).
        heading_pattern = re.compile(
            r"(?<=[a-z0-9\)])\s+(?=[A-Z][A-Za-z ]{2,40}:\s)"
        )
        text = heading_pattern.sub(". ", text)

        # FIX #7: titik di DALAM tanda kurung (mis. kutipan akademik
        # "(Rifky, A., 2022)") sebelumnya dianggap akhir kalimat oleh
        # split berbasis titik, memutus teks jadi fragmen aneh seperti
        # "A, 2022) Basis data adalah..." dan "...(Rifky.". Lindungi
        # dulu semua titik di dalam kurung dengan placeholder, split
        # normal, baru kembalikan.
        PLACEHOLDER = "\x00DOT\x00"

        def _protect_parens(match):
            return match.group(0).replace(".", PLACEHOLDER)

        text_protected = re.sub(r"\([^()]*\)", _protect_parens, text)

        raw = re.split(r"(?<=[.!?])\s+", text_protected.strip())
        sentences = [s.strip().replace(PLACEHOLDER, ".") for s in raw if len(s.strip()) > 15]

        # FIX #8: buang kalimat yang sebenarnya PERTANYAAN/instruksi
        # belajar tertanam di materi (mis. "Sebutkan perbedaan antara
        # data dan informasi.") -- kalimat semacam ini tidak boleh
        # dipakai sebagai sumber cloze ATAU sebagai "jawaban ideal"
        # esai, karena isinya pertanyaan, bukan fakta/jawaban.
        question_starters = (
            "sebutkan", "jelaskan", "uraikan", "apa", "mengapa",
            "bagaimana", "tuliskan", "deskripsikan", "identifikasi",
            "berikan contoh", "jelaskanlah", "kemukakan",
        )

        def _is_question_like(s: str) -> bool:
            s_lower = s.strip().lower()
            if s_lower.endswith("?"):
                return True
            return s_lower.startswith(question_starters)

        sentences = [s for s in sentences if not _is_question_like(s)]

        return sentences

    def extract_keywords(self, text: str, top_n: int = 15,
                          valid_sentences: Optional[List[str]] = None) -> List[str]:
        """FIX #2 + FIX #3: filter stopword Indonesia, dan validasi
        setiap keyphrase benar-benar muncul utuh di SATU kalimat
        (mencegah n-gram yang menyambung dua kalimat berbeda)."""
        pairs = self.kw_model.extract_keywords(
            text,
            keyphrase_ngram_range=(1, 2),
            stop_words=INDONESIAN_STOPWORDS,  # FIX #2
            top_n=top_n * 2,  # ambil lebih banyak, karena sebagian akan difilter
        )
        candidates = [kw for kw, score in pairs]

        if valid_sentences is None:
            return candidates[:top_n]

        # FIX #3: keyphrase harus muncul utuh di dalam SATU kalimat
        validated = []
        for kw in candidates:
            kw_lower = kw.lower()
            if any(kw_lower in s.lower() for s in valid_sentences):
                validated.append(kw)
            if len(validated) >= top_n:
                break

        return validated

    def _dedup_keywords(self, keywords: List[str], threshold: float = 0.93) -> List[str]:
        """FIX #4 (revisi): threshold dinaikkan drastis (0.75 -> 0.93).
        Sebelumnya terlalu agresif -- untuk materi bertopik sempit
        (mis. satu segmen khusus membahas MySQL), hampir semua keyword
        dianggap 'mirip' dan ikut terbuang, sehingga kuota soal esai
        tidak tercapai (materi MySQL cuma hasilkan 2 dari target 5+).
        Sekarang cuma buang yang BENAR-BENAR nyaris identik; dedup
        konten yang sebenarnya (bukan sekadar kemiripan topik) tetap
        ditangani oleh used_answer_keys di generate_essay()."""
        from sentence_transformers import util

        if len(keywords) <= 1:
            return keywords

        embeddings = self._embed(keywords)
        kept: List[str] = []
        kept_idx: List[int] = []

        for i, kw in enumerate(keywords):
            is_dup = False
            for j in kept_idx:
                sim = float(util.cos_sim(embeddings[i], embeddings[j])[0][0])
                if sim >= threshold:
                    is_dup = True
                    break
            if not is_dup:
                kept.append(kw)
                kept_idx.append(i)

        return kept

    def _embed(self, texts: List[str]):
        return self.embedder.encode(texts, convert_to_tensor=True)

    # -----------------------------------------------------------------
    # Soal PG -- cloze deletion + distractor semantik
    # -----------------------------------------------------------------
    def generate_pg(self, content_text: str, n: int, keywords: Optional[List[str]] = None) -> List[PGQuestion]:
        from sentence_transformers import util

        sentences = self.split_sentences(content_text)
        keywords = keywords or self.extract_keywords(
            content_text, top_n=max(n * 2, 10), valid_sentences=sentences
        )

        if not sentences or not keywords:
            return []

        kw_embeddings = self._embed(keywords)
        questions: List[PGQuestion] = []
        used_sentences = set()

        candidate_sentences = [s for s in sentences if DEFINITIONAL_RE.search(s)]
        if len(candidate_sentences) < n:
            candidate_sentences += [s for s in sentences if s not in candidate_sentences]

        for sentence in candidate_sentences:
            if len(questions) >= n:
                break
            if sentence in used_sentences:
                continue

            # FIX #9: matching & substitusi keyword HARUS word-boundary
            # aware. Sebelumnya `kw.lower() in sentence.lower()` cocok
            # dengan substring di TENGAH kata lain (mis. kw="data"
            # cocok di dalam "database"), merusak kata saat disubstitusi
            # jadi blank (mis. "database" -> "____________base").
            matched_kw = None
            matched_regex = None
            for kw in keywords:
                kw_pattern = re.compile(r"\b" + re.escape(kw) + r"\b", re.IGNORECASE)
                if kw_pattern.search(sentence):
                    matched_kw = kw
                    matched_regex = kw_pattern
                    break
            if matched_kw is None:
                continue

            question_text = matched_regex.sub("____________", sentence, count=1)

            correct_idx = keywords.index(matched_kw)
            sims = util.cos_sim(kw_embeddings[correct_idx], kw_embeddings)[0]
            matched_word_count = len(matched_kw.split())

            candidates = [
                (keywords[i], float(sims[i]))
                for i in range(len(keywords))
                if keywords[i].lower() != matched_kw.lower()
            ]

            # FIX #5: prioritaskan distractor dengan JUMLAH KATA SAMA
            # seperti matched_kw -- substitusi bentuk yang sepadan
            # jauh lebih kecil kemungkinan merusak struktur kalimat
            # dibanding menukar unigram dengan bigram atau sebaliknya.
            same_shape = [c for c in candidates if len(c[0].split()) == matched_word_count]
            other_shape = [c for c in candidates if len(c[0].split()) != matched_word_count]

            mid_range_same = [c for c in same_shape if 0.25 <= c[1] <= 0.75]
            mid_range_same.sort(key=lambda x: -x[1])
            distractors = [c[0] for c in mid_range_same[:3]]

            if len(distractors) < 3:
                mid_range_other = [c for c in other_shape if 0.25 <= c[1] <= 0.75]
                mid_range_other.sort(key=lambda x: -x[1])
                remaining = [c[0] for c in mid_range_other if c[0] not in distractors]
                distractors += remaining[: (3 - len(distractors))]

            if len(distractors) < 3:
                remaining = [c[0] for c in candidates if c[0] not in distractors]
                distractors += remaining[: (3 - len(distractors))]

            if len(distractors) < 3:
                continue

            options = distractors[:3] + [matched_kw]
            random.shuffle(options)

            questions.append(PGQuestion(
                question_text=question_text,
                options=options,
                correct_option=matched_kw,
                source_sentence=sentence,
            ))
            used_sentences.add(sentence)

        return questions

    # -----------------------------------------------------------------
    # Soal Esai -- KeyBERT + SentenceTransformer (Template & Ekstraktif)
    # -----------------------------------------------------------------
    ESSAY_TEMPLATES_SINGLE = [
        "Berdasarkan teks materi yang telah dibaca, apa pengertian dari {kw}?",
        "Sebutkan fungsi, tujuan, atau peran dari {kw} sebagaimana dijelaskan secara eksplisit dalam teks materi!",
        "Bagaimana penjelasan mengenai {kw} yang tertulis di dalam teks materi?",
        "Tuliskan poin penting dan penjelasan mengenai {kw} berdasarkan teks materi yang baru Anda baca!",
    ]
    ESSAY_TEMPLATES_PAIR = [
        "Berdasarkan teks materi yang telah dibaca, jelaskan perbedaan antara {kw1} dan {kw2}!",
        "Sebutkan keterkaitan atau hubungan antara {kw1} dan {kw2} sebagaimana diuraikan secara eksplisit dalam materi!",
    ]

    def generate_essay(self, content_text: str, n: int, keywords: Optional[List[str]] = None) -> List[EssayQuestion]:
        from sentence_transformers import util

        sentences = self.split_sentences(content_text)
        keywords = keywords or self.extract_keywords(
            content_text, top_n=max(n * 2, 10), valid_sentences=sentences
        )

        if not sentences or not keywords:
            return []

        # Dedup keyword yang maknanya terlalu mirip
        keywords = self._dedup_keywords(keywords)

        sent_embeddings = self._embed(sentences)
        kw_embeddings = self._embed(keywords)

        questions: List[EssayQuestion] = []
        used_keywords = set()
        used_answer_keys = set()  # Cegah duplikat jawaban ideal

        n_pair = n // 2
        n_single = n - n_pair

        for kw in keywords:
            if len(questions) >= n_single:
                break
            if kw in used_keywords:
                continue

            answer_key = self._best_matching_sentence(kw, sentences, sent_embeddings)

            if answer_key in used_answer_keys:
                used_keywords.add(kw)
                continue

            template = random.choice(self.ESSAY_TEMPLATES_SINGLE)
            question_text = template.format(kw=kw)

            questions.append(EssayQuestion(question_text=question_text, answer_key=answer_key, keywords_used=[kw]))
            used_keywords.add(kw)
            used_answer_keys.add(answer_key)

        # Backfill jika kuota single belum tercapai dengan kalimat kaya informasi
        if len(questions) < n_single:
            unused_sentences = [s for s in sentences if s not in used_answer_keys and len(s.strip()) > 35]
            for extra_sentence in unused_sentences:
                if len(questions) >= n_single:
                    break
                question_text = f"Berdasarkan materi pembelajaran yang telah dibaca, jelaskan maksud dan pemahaman Anda mengenai konsep berikut: '{extra_sentence}'!"
                questions.append(EssayQuestion(
                    question_text=question_text, answer_key=extra_sentence, keywords_used=[]
                ))
                used_answer_keys.add(extra_sentence)

        pairs_added = 0
        for i in range(len(keywords)):
            if pairs_added >= n_pair:
                break
            for j in range(i + 1, len(keywords)):
                if pairs_added >= n_pair:
                    break
                sim = float(util.cos_sim(kw_embeddings[i], kw_embeddings[j])[0][0])
                if 0.3 <= sim <= 0.8:
                    kw1, kw2 = keywords[i], keywords[j]
                    answer_key = self._best_matching_sentence(f"{kw1} {kw2}", sentences, sent_embeddings)

                    if answer_key in used_answer_keys:
                        continue

                    template = random.choice(self.ESSAY_TEMPLATES_PAIR)
                    question_text = template.format(kw1=kw1, kw2=kw2)

                    questions.append(EssayQuestion(
                        question_text=question_text, answer_key=answer_key, keywords_used=[kw1, kw2]
                    ))
                    used_answer_keys.add(answer_key)
                    pairs_added += 1

        return questions[:n]

    def _best_matching_sentence(self, query: str, sentences: List[str], sent_embeddings) -> str:
        from sentence_transformers import util
        query_emb = self._embed([query])
        sims = util.cos_sim(query_emb, sent_embeddings)[0]
        best_idx = int(sims.argmax())
        
        # Ambil kalimat terbaik
        best_sent = sentences[best_idx]
        
        # Jika kalimat terlalu pendek (<40 char) dan ada kalimat berikutnya yang berhubungan, gabungkan
        if len(best_sent) < 40 and best_idx + 1 < len(sentences):
            next_sent = sentences[best_idx + 1]
            if len(next_sent) > 20:
                return f"{best_sent} {next_sent}"
                
        return best_sent

    # -----------------------------------------------------------------
    # Entry point sesuai level segmen (pakai kuota dari FR-23)
    # -----------------------------------------------------------------
    def generate_for_segment(
        self,
        content_text: str,
        segment_level: str,
        custom_pg: Optional[int] = None,
        custom_essay: Optional[int] = None
    ) -> Dict:
        quota = SEGMENT_QUOTA.get(segment_level, {"pg": 4, "essay": 1})
        target_pg = max(0, int(custom_pg)) if custom_pg is not None else quota["pg"]
        target_essay = max(0, int(custom_essay)) if custom_essay is not None else quota["essay"]

        sentences = self.split_sentences(content_text)
        keywords = self.extract_keywords(
            content_text, top_n=max(target_pg, target_essay, 5) * 2, valid_sentences=sentences
        )

        pg = self.generate_pg(content_text, target_pg, keywords=keywords) if target_pg > 0 else []
        essay = self.generate_essay(content_text, target_essay, keywords=keywords) if target_essay > 0 else []

        return {
            "segment_level": segment_level,
            "target_pg": target_pg,
            "generated_pg": len(pg),
            "target_essay": target_essay,
            "generated_essay": len(essay),
            "pg_questions": pg,
            "essay_questions": essay,
        }


def get_generator() -> LightweightQuestionGenerator:
    global _generator_instance
    if _generator_instance is None:
        with _generator_lock:
            if _generator_instance is None:
                _generator_instance = LightweightQuestionGenerator()
    return _generator_instance