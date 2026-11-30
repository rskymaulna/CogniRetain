"""
ai_generator.py
================
Service layer untuk generasi soal menggunakan Multi-AI Cascade & KeyBERT + SentenceTransformer.

Fungsi utama:
- generate_questions_indobert(): generate soal PG & Esai via Multi-AI Cascade / KeyBERT lokal
- load_staging_questions() / save_staging_questions(): manajemen staging draft JSON
"""

import os
import json
import re
import logging
from typing import Dict, Any, List, Optional

logger = logging.getLogger(__name__)

STAGING_DIR = os.path.join("storage", "staging", "questions")
os.makedirs(STAGING_DIR, exist_ok=True)


def get_staging_file_path(module_id: int) -> str:
    return os.path.join(STAGING_DIR, f"module_{module_id}_draft.json")


def load_staging_questions(module_id: int) -> List[Dict[str, Any]]:
    path = get_staging_file_path(module_id)
    if os.path.exists(path):
        try:
            with open(path, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            return []
    return []


def save_staging_questions(module_id: int, questions: List[Dict[str, Any]]) -> None:
    path = get_staging_file_path(module_id)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(questions, f, ensure_ascii=False, indent=2)


def generate_questions_indobert(
    content_text: str,
    segment_level: str,
    segment_ref_id: int,
    module_id: int,
    pg_count: Optional[int] = None,
    essay_count: Optional[int] = None
) -> List[Dict[str, Any]]:
    """
    Menghasilkan soal PG dan Esai menggunakan sistem Multi-Provider Cascading:
    1. Gemini AI (Tier 1)
    2. Qwen2.5-7B-Instruct via Hugging Face (Tier 2)
    3. DeepSeek AI (Tier 3)
    4. Groq / xAI Grok (Tier 4)
    5. KeyBERT + SentenceTransformer (Lokal Fallback)
    
    Mendukung kustomisasi kuota (hingga 30 soal) atau default:
    - subchapter/subbab: 4 PG, 1 Esai (Total 5 Soal)
    - module/modul: 10 PG, 5 Esai (Total 15 Soal)
    """
    import logging
    logger = logging.getLogger(__name__)

    # Mapping level dari database ke generator
    level_map = {
        "subchapter": "subbab",
        "chapter": "bab",
        "module": "modul",
        "subbab": "subbab",
        "bab": "bab",
        "modul": "modul",
    }
    gen_level = level_map.get(segment_level, "subbab")

    parsed_questions: List[Dict[str, Any]] = []
    used_cloud_ai = False

    def _get_val(obj, key, default=None):
        if isinstance(obj, dict):
            return obj.get(key, default)
        return getattr(obj, key, default)

    # 1. Coba generator Multi-Provider Cascading (Gemini > Qwen HF > Groq/Grok > DeepSeek)
    try:
        from app.services.multi_ai_generator import get_cascade_question_generator
        cascade_gen = get_cascade_question_generator()
        result = cascade_gen.generate_for_segment(content_text, gen_level, custom_pg=pg_count, custom_essay=essay_count)

        if result and (result.get("pg_questions") or result.get("essay_questions")):
            # Parse PG Questions
            for q in result.get("pg_questions", []):
                q_text = _get_val(q, "question_text", "").strip()
                options = _get_val(q, "options", [])
                correct = str(_get_val(q, "correct_option", "A")).strip().upper()
                if correct and len(correct) > 1:
                    correct = correct[0]

                labeled_options = []
                for opt in options:
                    labeled_options.append(opt if re.match(r"^[A-D]\.\s*", opt) else f"{opt}")

                if q_text and len(labeled_options) >= 2:
                    parsed_questions.append({
                        "segment_level": segment_level,
                        "segment_ref_id": segment_ref_id,
                        "question_type": "pg",
                        "question_text": q_text,
                        "options": labeled_options,
                        "correct_option": correct,
                        "answer_key": None,
                        "status": "pending",
                        "module_id": module_id,
                    })

            # Parse Essay Questions
            for q in result.get("essay_questions", []):
                q_text = _get_val(q, "question_text", "").strip()
                ans_key = _get_val(q, "answer_key", "").strip()
                if q_text and ans_key:
                    parsed_questions.append({
                        "segment_level": segment_level,
                        "segment_ref_id": segment_ref_id,
                        "question_type": "essay",
                        "question_text": q_text,
                        "options": None,
                        "correct_option": None,
                        "answer_key": ans_key,
                        "status": "pending",
                        "module_id": module_id,
                    })

            used_cloud_ai = True
            logger.info(f"[AI Generator] Soal berhasil digenerate via {result.get('model_used', 'AI Cascade')}.")
    except Exception as e:
        logger.warning(f"[AI Generator] Multi-AI Cascade mengalami error ({e}), beralih ke generator lokal...")

    # 2. Fallback ke generator lokal (KeyBERT + SentenceTransformer) jika semua cloud provider gagal
    if not used_cloud_ai or not parsed_questions:
        logger.info(f"[AI Generator] Menggunakan generator lokal KeyBERT + SentenceTransformer untuk level: {gen_level}")
        try:
            from app.services.question_generation import get_generator
            generator = get_generator()
            result = generator.generate_for_segment(content_text, gen_level, custom_pg=pg_count, custom_essay=essay_count)

            for q in result.get("pg_questions", []):
                q_text = _get_val(q, "question_text", "").strip()
                raw_opts = _get_val(q, "options", [])
                correct_orig = _get_val(q, "correct_option", "A")

                labeled_options = []
                labels = ["A", "B", "C", "D"]
                correct_label = "A"
                for idx, opt in enumerate(raw_opts):
                    label = labels[idx] if idx < len(labels) else str(idx)
                    labeled_options.append(f"{label}. {opt}")
                    if opt == correct_orig or label == correct_orig:
                        correct_label = label

                if q_text and len(labeled_options) >= 2:
                    parsed_questions.append({
                        "segment_level": segment_level,
                        "segment_ref_id": segment_ref_id,
                        "question_type": "pg",
                        "question_text": q_text,
                        "options": labeled_options,
                        "correct_option": correct_label,
                        "answer_key": None,
                        "status": "pending",
                        "module_id": module_id,
                    })

            for q in result.get("essay_questions", []):
                q_text = _get_val(q, "question_text", "").strip()
                ans_key = _get_val(q, "answer_key", "").strip()
                if q_text and ans_key:
                    parsed_questions.append({
                        "segment_level": segment_level,
                        "segment_ref_id": segment_ref_id,
                        "question_type": "essay",
                        "question_text": q_text,
                        "options": None,
                        "correct_option": None,
                        "answer_key": ans_key,
                        "status": "pending",
                        "module_id": module_id,
                    })
        except Exception as e_local:
            logger.error(f"[AI Generator] Generator lokal juga mengalami error: {e_local}")

    # Assign draft IDs & merge with existing staging
    existing = load_staging_questions(module_id)
    # Hapus draf lama untuk segmen ini, pertahankan draf segmen lain
    all_drafts = [
        d for d in existing
        if not (d.get("segment_level") == segment_level
                and d.get("segment_ref_id") == segment_ref_id)
    ]
    start_id = len(all_drafts) + 1
    for idx, q in enumerate(parsed_questions):
        q["draft_id"] = start_id + idx

    all_drafts.extend(parsed_questions)
    save_staging_questions(module_id, all_drafts)

    return parsed_questions
