"""
question_generation.py
=======================
Generasi soal PG & Esai dari content_text hasil segmentasi,
TANPA memanggil API generatif (Gemini/GPT/dsb).

Pendekatan:
- Ekstraksi kata kunci: KeyBERT (berbasis embedding, bukan LLM generatif)
- Soal PG: cloze deletion (hilangkan istilah kunci dari kalimat definitif)
           + distractor dicari lewat cosine similarity embedding
- Soal Esai: template pertanyaan terparametrisasi + jawaban ideal diambil
             SECARA EKSTRAKTIF (kalimat asli materi paling relevan),
             bukan disusun ulang oleh model.

Model embedding dipakai untuk 2 hal: (1) KeyBERT butuh embedding utk
menilai relevansi kandidat kata kunci, (2) mencari distractor/jawaban
esai lewat cosine similarity. Model default ringan (~120MB) dan
mendukung Bahasa Indonesia.
"""

import re
import random
from dataclasses import dataclass, field
from typing import List, Dict, Optional

from sentence_transformers import SentenceTransformer, util
from keybert import KeyBERT


# Kuantitas soal per level segmen -- sesuai FR-23 di requirements.md
SEGMENT_QUOTA = {
    "subbab": {"pg": 10, "essay": 5},
    "bab":    {"pg": 15, "essay": 7},
    "modul":  {"pg": 30, "essay": 10},
}

DEFINITIONAL_PATTERNS = [
    r"\badalah\b", r"\bmerupakan\b", r"\bdisebut\b", r"\byaitu\b", r"\bialah\b",
]
DEFINITIONAL_RE = re.compile("|".join(DEFINITIONAL_PATTERNS), re.IGNORECASE)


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
    """
    Kelas utama. Muat model sekali (mahal), lalu dipakai berulang untuk
    banyak segmen (murah/cepat setelah model termuat).
    """

    def __init__(self, model_name: str = "paraphrase-multilingual-MiniLM-L12-v2"):
        self.embedder = SentenceTransformer(model_name)
        self.kw_model = KeyBERT(model=self.embedder)

    # -----------------------------------------------------------------
    # Util dasar
    # -----------------------------------------------------------------
    @staticmethod
    def split_sentences(text: str) -> List[str]:
        # Pemisah kalimat sederhana berbasis tanda baca akhir kalimat.
        # Cukup untuk teks materi formal Bahasa Indonesia; bisa diganti
        # dengan tokenizer lebih canggih (mis. Sastrawi) bila perlu.
        raw = re.split(r"(?<=[.!?])\s+", text.strip())
        return [s.strip() for s in raw if len(s.strip()) > 15]

    def extract_keywords(self, text: str, top_n: int = 15) -> List[str]:
        pairs = self.kw_model.extract_keywords(
            text,
            keyphrase_ngram_range=(1, 2),
            stop_words=None,       # stopword Indonesia bisa ditambahkan (mis. daftar Sastrawi)
            top_n=top_n,
        )
        return [kw for kw, score in pairs]

    def _embed(self, texts: List[str]):
        return self.embedder.encode(texts, convert_to_tensor=True)

    # -----------------------------------------------------------------
    # Soal PG -- cloze deletion + distractor semantik
    # -----------------------------------------------------------------
    def generate_pg(self, content_text: str, n: int, keywords: Optional[List[str]] = None) -> List[PGQuestion]:
        sentences = self.split_sentences(content_text)
        keywords = keywords or self.extract_keywords(content_text, top_n=max(n * 2, 10))

        if not sentences or not keywords:
            return []

        kw_embeddings = self._embed(keywords)
        questions: List[PGQuestion] = []
        used_sentences = set()

        # Prioritaskan kalimat definitif (mengandung "adalah", "merupakan", dst.)
        candidate_sentences = [s for s in sentences if DEFINITIONAL_RE.search(s)]
        if len(candidate_sentences) < n:
            candidate_sentences += [s for s in sentences if s not in candidate_sentences]

        for sentence in candidate_sentences:
            if len(questions) >= n:
                break
            if sentence in used_sentences:
                continue

            # cari keyword yang paling relevan & benar-benar muncul di kalimat ini
            matched_kw = None
            for kw in keywords:
                if kw.lower() in sentence.lower():
                    matched_kw = kw
                    break
            if matched_kw is None:
                continue

            # buat pertanyaan cloze
            pattern = re.compile(re.escape(matched_kw), re.IGNORECASE)
            question_text = pattern.sub("____________", sentence, count=1)

            # cari distractor: keyword lain dengan similarity "sedang"
            # (terlalu mirip = ambigu, terlalu jauh = terlalu mudah ditebak)
            correct_idx = keywords.index(matched_kw)
            sims = util.cos_sim(kw_embeddings[correct_idx], kw_embeddings)[0]
            candidates = [
                (keywords[i], float(sims[i]))
                for i in range(len(keywords))
                if keywords[i].lower() != matched_kw.lower()
            ]
            # ambil yang similarity-nya di rentang "cukup mirip" (0.25 - 0.75)
            mid_range = [c for c in candidates if 0.25 <= c[1] <= 0.75]
            mid_range.sort(key=lambda x: -x[1])
            distractors = [c[0] for c in mid_range[:3]]

            if len(distractors) < 3:
                # lengkapi dari sisa kandidat kalau kurang
                remaining = [c[0] for c in candidates if c[0] not in distractors]
                distractors += remaining[: (3 - len(distractors))]

            if len(distractors) < 3:
                continue  # materi terlalu pendek utk membentuk 3 distractor -> skip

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
    # Soal Esai -- template terparametrisasi + jawaban ekstraktif
    # -----------------------------------------------------------------
    ESSAY_TEMPLATES_SINGLE = [
        "Jelaskan pengertian dari {kw}.",
        "Mengapa {kw} penting dalam konteks materi ini?",
        "Uraikan fungsi atau peran dari {kw} berdasarkan materi yang telah dipelajari.",
    ]
    ESSAY_TEMPLATES_PAIR = [
        "Jelaskan perbedaan antara {kw1} dan {kw2}.",
        "Jelaskan hubungan antara {kw1} dan {kw2}.",
    ]

    def generate_essay(self, content_text: str, n: int, keywords: Optional[List[str]] = None) -> List[EssayQuestion]:
        sentences = self.split_sentences(content_text)
        keywords = keywords or self.extract_keywords(content_text, top_n=max(n * 2, 10))

        if not sentences or not keywords:
            return []

        sent_embeddings = self._embed(sentences)
        kw_embeddings = self._embed(keywords)

        questions: List[EssayQuestion] = []
        used_keywords = set()

        # Susun urutan kombinasi: sebagian single-keyword, sebagian pasangan keyword
        n_pair = n // 2
        n_single = n - n_pair

        # --- Template single keyword ---
        for kw in keywords:
            if len(questions) >= n_single:
                break
            if kw in used_keywords:
                continue
            template = random.choice(self.ESSAY_TEMPLATES_SINGLE)
            question_text = template.format(kw=kw)
            answer_key = self._best_matching_sentence(kw, sentences, sent_embeddings)
            questions.append(EssayQuestion(question_text=question_text, answer_key=answer_key, keywords_used=[kw]))
            used_keywords.add(kw)

        # --- Template pasangan keyword (similarity sedang = cukup terkait tapi beda) ---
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
                    template = random.choice(self.ESSAY_TEMPLATES_PAIR)
                    question_text = template.format(kw1=kw1, kw2=kw2)
                    answer_key = self._best_matching_sentence(f"{kw1} {kw2}", sentences, sent_embeddings)
                    questions.append(EssayQuestion(
                        question_text=question_text, answer_key=answer_key, keywords_used=[kw1, kw2]
                    ))
                    pairs_added += 1

        return questions[:n]

    def _best_matching_sentence(self, query: str, sentences: List[str], sent_embeddings) -> str:
        query_emb = self._embed([query])
        sims = util.cos_sim(query_emb, sent_embeddings)[0]
        best_idx = int(sims.argmax())
        return sentences[best_idx]

    # -----------------------------------------------------------------
    # Entry point sesuai level segmen (pakai kuota dari FR-23)
    # -----------------------------------------------------------------
    def generate_for_segment(self, content_text: str, segment_level: str) -> Dict:
        if segment_level not in SEGMENT_QUOTA:
            raise ValueError(f"segment_level harus salah satu dari {list(SEGMENT_QUOTA)}")

        quota = SEGMENT_QUOTA[segment_level]
        keywords = self.extract_keywords(content_text, top_n=max(quota["pg"], quota["essay"]) * 2)

        pg = self.generate_pg(content_text, quota["pg"], keywords=keywords)
        essay = self.generate_essay(content_text, quota["essay"], keywords=keywords)

        return {
            "segment_level": segment_level,
            "target_pg": quota["pg"],
            "generated_pg": len(pg),
            "target_essay": quota["essay"],
            "generated_essay": len(essay),
            "pg_questions": pg,
            "essay_questions": essay,
        }


if __name__ == "__main__":
    import sys

    if len(sys.argv) != 3:
        print("Penggunaan: python question_generation.py <path_file_txt_materi> <subbab|bab|modul>")
        sys.exit(1)

    path, level = sys.argv[1], sys.argv[2]
    with open(path, "r", encoding="utf-8") as f:
        text = f.read()

    print("Memuat model embedding (sekali saja, mungkin unduh dari HuggingFace)...")
    generator = LightweightQuestionGenerator()

    result = generator.generate_for_segment(text, level)

    print(f"\n=== Soal PG ({result['generated_pg']}/{result['target_pg']}) ===")
    for i, q in enumerate(result["pg_questions"], 1):
        print(f"{i}. {q.question_text}")
        for opt in q.options:
            mark = "*" if opt == q.correct_option else " "
            print(f"   [{mark}] {opt}")

    print(f"\n=== Soal Esai ({result['generated_essay']}/{result['target_essay']}) ===")
    for i, q in enumerate(result["essay_questions"], 1):
        print(f"{i}. {q.question_text}")
        print(f"   Kunci jawaban (ekstraktif): {q.answer_key}")
