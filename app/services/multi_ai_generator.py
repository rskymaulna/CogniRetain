"""
multi_ai_generator.py
=====================
Sistem Generator Soal Multi-Provider dengan Hierarki Cascading Fallback:
1. Gemini (Tier 1 - Primary)
2. Qwen2.5-7B-Instruct via Hugging Face (Tier 2)
3. DeepSeek (Tier 3)
4. Groq / xAI Grok (Tier 4)
5. KeyBERT + SentenceTransformer / Template Lokal (Tier 5 - Final Safety Net)

Jika salah satu provider mengalami rate limit, kehabisan kuota, atau error jaringan,
sistem secara otomatis dan mulus beralih ke provider berikutnya sesuai hierarki.
"""

import os
import re
import json
import logging
import requests
from typing import Dict, Any, List, Optional, Tuple
from dataclasses import dataclass
from dotenv import load_dotenv

load_dotenv()

logger = logging.getLogger(__name__)

# Kuantitas soal per level segmen -- Subbab (4 PG, 1 Esai), Modul (10 PG, 5 Esai)
SEGMENT_QUOTA = {
    "subbab": {"pg": 4, "essay": 1},
    "modul":  {"pg": 10, "essay": 5},
    "subchapter": {"pg": 4, "essay": 1},
    "module":     {"pg": 10, "essay": 5},
}


@dataclass
class PGQuestionItem:
    question_text: str
    options: List[str]
    correct_option: str  # 'A', 'B', 'C', or 'D'
    explanation: Optional[str] = None


@dataclass
class EssayQuestionItem:
    question_text: str
    answer_key: str
    explanation: Optional[str] = None


# =====================================================================
# Universal Helper: Resilient JSON Extractor
# =====================================================================
def _extract_balanced_objects(text: str) -> List[str]:
    """Mengekstrak setiap blok JSON { ... } secara berimbang untuk mencegah cross-matching antar soal."""
    objects = []
    start = None
    depth = 0
    in_string = False
    escape = False
    for idx, char in enumerate(text):
        if char == '"' and not escape:
            in_string = not in_string
        elif not in_string:
            if char == '{':
                if depth == 0:
                    start = idx
                depth += 1
            elif char == '}':
                depth -= 1
                if depth == 0 and start is not None:
                    objects.append(text[start:idx+1])
                    start = None
        if char == '\\' and not escape:
            escape = True
        else:
            escape = False
    return objects


def extract_json_robust(text: str) -> Optional[Dict[str, Any]]:
    """Mengekstrak dan mem-parse JSON dari respons model LLM secara multi-tier & anti-leakage."""
    if not text:
        return None

    cleaned = text.strip()

    # 1. Bersihkan format markdown ```json ... ``` atau ``` ... ```
    if "```json" in cleaned:
        match = re.search(r"```json\s*(.*?)\s*```", cleaned, re.DOTALL)
        if match:
            cleaned = match.group(1).strip()
    elif "```" in cleaned:
        match = re.search(r"```\s*(.*?)\s*```", cleaned, re.DOTALL)
        if match:
            cleaned = match.group(1).strip()

    # 2. Parse langsung dengan strict=False (mengizinkan newline dalam string)
    try:
        data = json.loads(cleaned, strict=False)
        if isinstance(data, dict) and ("pg_questions" in data or "essay_questions" in data):
            return data
    except Exception:
        pass

    # 3. Potong substring antara { pertama dan } terakhir
    start = cleaned.find("{")
    end = cleaned.rfind("}")
    if start != -1 and end != -1 and end > start:
        sub = cleaned[start:end+1]
        try:
            data = json.loads(sub, strict=False)
            if isinstance(data, dict) and ("pg_questions" in data or "essay_questions" in data):
                return data
        except Exception:
            cleaned = sub

    # 4. Perbaikan sintaks umum JSON (trailing commas, unquoted keys)
    try:
        fixed = re.sub(r',\s*([\]}])', r'\1', cleaned)
        fixed = re.sub(r'([{,]\s*)([a-zA-Z_][a-zA-Z0-9_]*)\s*:', r'\1"\2":', fixed)
        data = json.loads(fixed, strict=False)
        if isinstance(data, dict) and ("pg_questions" in data or "essay_questions" in data):
            return data
    except Exception:
        pass

    # 5. Granular Section-Based & Isolated Object Fallback (Anti-Leakage)
    pg_list = []
    essay_list = []

    # Isolasi blok pg_questions
    pg_match = re.search(r'"pg_questions"\s*:\s*\[(.*?)(?:\]\s*,\s*"essay_questions"|\]\s*\})', cleaned, re.DOTALL)
    if pg_match:
        pg_section = pg_match.group(1)
        for obj_str in _extract_balanced_objects(pg_section):
            try:
                obj = json.loads(obj_str, strict=False)
                if "question_text" in obj and "options" in obj and "correct_option" in obj:
                    pg_list.append(obj)
                    continue
            except Exception:
                pass
            
            # Fallback regex strictly dalam lingkup 1 objek ini
            q_m = re.search(r'"question_text"\s*:\s*"(.*?)"', obj_str, re.DOTALL)
            ans_m = re.search(r'"correct_option"\s*:\s*"([A-Da-d])"', obj_str)
            opts = re.findall(r'"([A-Da-d]\..*?)"', obj_str)
            if not opts:
                raw_opts = re.findall(r'"options"\s*:\s*\[(.*?)\]', obj_str, re.DOTALL)
                if raw_opts:
                    opts = re.findall(r'"(.*?)"', raw_opts[0])
            if q_m and ans_m and len(opts) >= 2:
                pg_list.append({
                    "question_text": q_m.group(1).strip(),
                    "options": opts,
                    "correct_option": ans_m.group(1).strip().upper()
                })

    # Isolasi blok essay_questions
    essay_match = re.search(r'"essay_questions"\s*:\s*\[(.*?)(?:\]\s*\})', cleaned, re.DOTALL)
    if essay_match:
        essay_section = essay_match.group(1)
        for obj_str in _extract_balanced_objects(essay_section):
            try:
                obj = json.loads(obj_str, strict=False)
                if "question_text" in obj and "answer_key" in obj:
                    essay_list.append(obj)
                    continue
            except Exception:
                pass
            
            # Fallback regex strictly dalam lingkup 1 objek ini
            q_m = re.search(r'"question_text"\s*:\s*"(.*?)"', obj_str, re.DOTALL)
            ans_m = re.search(r'"answer_key"\s*:\s*"(.*?)"', obj_str, re.DOTALL)
            if q_m and ans_m:
                essay_list.append({
                    "question_text": q_m.group(1).strip(),
                    "answer_key": ans_m.group(1).strip()
                })

    # Jika section parsing tidak menemukan apa-apa, parse semua balanced objects di cleaned
    if not pg_list and not essay_list:
        for obj_str in _extract_balanced_objects(cleaned):
            try:
                obj = json.loads(obj_str, strict=False)
                if "options" in obj and "correct_option" in obj:
                    pg_list.append(obj)
                elif "answer_key" in obj:
                    essay_list.append(obj)
            except Exception:
                if '"answer_key"' in obj_str:
                    q_m = re.search(r'"question_text"\s*:\s*"(.*?)"', obj_str, re.DOTALL)
                    ans_m = re.search(r'"answer_key"\s*:\s*"(.*?)"', obj_str, re.DOTALL)
                    if q_m and ans_m:
                        essay_list.append({
                            "question_text": q_m.group(1).strip(),
                            "answer_key": ans_m.group(1).strip()
                        })
                elif '"correct_option"' in obj_str:
                    q_m = re.search(r'"question_text"\s*:\s*"(.*?)"', obj_str, re.DOTALL)
                    ans_m = re.search(r'"correct_option"\s*:\s*"([A-Da-d])"', obj_str)
                    opts = re.findall(r'"([A-Da-d]\..*?)"', obj_str)
                    if q_m and ans_m and len(opts) >= 2:
                        pg_list.append({
                            "question_text": q_m.group(1).strip(),
                            "options": opts,
                            "correct_option": ans_m.group(1).strip().upper()
                        })

    if pg_list or essay_list:
        return {
            "pg_questions": pg_list,
            "essay_questions": essay_list
        }

    return None


def build_academic_prompt(content_text: str, n_pg: int, n_essay: int, segment_level: str) -> Tuple[str, str]:
    """Menghasilkan system dan user prompt terstandarisasi untuk menguji ingatan konsep substantif & Retrieval Practice."""
    system_prompt = (
        "Anda adalah dosen dan pakar evaluasi akademik perguruan tinggi berbasis Retrieval Practice & Active Recall. "
        "Tugas Anda adalah membuat soal ujian yang menguji pemahaman dan ingatan konsep substantif mahasiswa "
        "(definisi istilah, fungsi, sintaks, cara kerja, karakteristik, perbandingan konsep, dan studi kasus) "
        "berdasarkan materi yang diberikan. "
        "Keluarkan output HANYA dalam format JSON baku murni tanpa teks pengantar atau penutup."
    )

    targets = []
    format_sections = []
    
    if n_pg > 0:
        targets.append(f"- Wajib buat TEPAT {n_pg} butir soal Pilihan Ganda (PG) di dalam array `pg_questions`")
        format_sections.append('''  "pg_questions": [
    {
      "question_text": "Teks pertanyaan pilihan ganda yang menguji konsep substantif...",
      "options": [
        "A. Opsi jawaban A",
        "B. Opsi jawaban B",
        "C. Opsi jawaban C",
        "D. Opsi jawaban D"
      ],
      "correct_option": "A",
      "explanation": "Penjelasan ilmiah mengapa opsi tersebut benar"
    }
  ]''')
    else:
        targets.append("- JANGAN BUAT SOAL PILIHAN GANDA (Array `pg_questions` harus bernilai array kosong `[]`)")
        format_sections.append('  "pg_questions": []')

    if n_essay > 0:
        targets.append(f"- Wajib buat TEPAT {n_essay} butir soal Esai di dalam array `essay_questions`")
        format_sections.append('''  "essay_questions": [
    {
      "question_text": "Teks pertanyaan esai konseptual yang mendalam...",
      "answer_key": "Jawaban ringkas 1-2 kalimat padat (maks 20-45 kata) yang langsung menjelaskan poin esensialnya...",
      "explanation": "Rujukan konsep dari materi pembelajaran"
    }
  ]''')
    else:
        targets.append("- JANGAN BUAT SOAL ESAI (Array `essay_questions` harus bernilai array kosong `[]`)")
        format_sections.append('  "essay_questions": []')

    target_rules_str = "\n".join(targets)
    format_json_str = "{\n" + ",\n".join(format_sections) + "\n}"

    user_prompt = f"""Bacalah dengan cermat teks materi pembelajaran berikut, lalu buatlah butir-butir soal ujian akademik yang berbobot dan menguji pemahaman konsep substantif mahasiswa (Retrieval Practice).

Tingkat Segmen Materi: {segment_level.upper()}
Target Kuantitas Soal (WAJIB DIPENUHI PERSIS):
{target_rules_str}

=====================================================================
PANDUAN KUALITAS & ATURAN KETAT PEMBUATAN SOAL:
=====================================================================
1. DILARANG KERAS MEMBUAT SOAL META-DOKUMEN / DAFTAR ISI / SUSUNAN TEKS:
   - JANGAN membuat soal tentang susunan/urutan topik (CONTOH DILARANG: "Topik pertama yang dijelaskan adalah...", "Topik setelah X adalah...", "Topik terakhir di bab ini adalah...").
   - JANGAN membuat soal yang meminta menyebutkan seluruh daftar isi/judul materi.
   - JANGAN membuat soal pencocokan kata sepele.

2. WAJIB 100% RELEVAN & BERSUMBER EKSKLUSIF DARI TOPIK/TEKS MATERI:
   - Seluruh butir soal, opsi jawaban, dan kunci jawaban WAJIB 100% bersumber dari topik, bidang ilmu, dan teks materi yang diberikan di bawah.
   - DILARANG KERAS membuat soal tentang topik di luar materi ini (misalnya: JANGAN membuat soal tentang basis data/SQL jika teks materinya tentang Akuntansi, Ekonomi, Manajemen, Hukum, Kesehatan, atau bidang studi lainnya).
   - Ujilah pemahaman konsep substantif yang dibahas di materi: definisi istilah, tujuan, ruang lingkup, fungsi, karakteristik, prinsip, klasifikasi, tahapan/metode, perbandingan konsep, atau analisis kasus nyata.

3. GAYA BAHASA ALAMI & AKADEMIK:
   - Gunakan gaya bahasa dosen penyusun ujian perguruan tinggi yang lugas, jelas, dan profesional.
   - HINDARI mengawali setiap pertanyaan dengan frasa robotik yang monoton seperti 'Berdasarkan teks materi...'. Langsung tanyakan intinya secara lugas dan terarah.

4. KUNCI JAWABAN ESAI (`answer_key`) - WAJIB RINGKAS & PADAT (CONCISE & ESSENTIAL):
   - Kunci jawaban HARUS RINGKAS, PADAT, ESENSIAL, dan LANGSUNG PADA INTI JAWABAN (Maksimal 1-2 kalimat fokus, atau sekitar 20 sampai 45 kata).
   - DILARANG KERAS membuat kunci jawaban yang bertele-tele, berparagraf-paragraf panjang, atau mengulang teks yang tidak perlu.
   - Fokuskan hanya pada poin/fakta kunci esensial agar penilaian semantik NLP (IndoBERT Cosine Similarity) dan pembacaan dosen/mahasiswa efisien dan tepat sasaran.

5. ATURAN FORMAT JSON:
   - Gunakan tanda kutip ganda (\") HANYA untuk key dan value JSON.
   - Gunakan tanda kutip tunggal (') jika ada istilah kutipan di dalam teks soal/opsi/kunci jawaban.
   - DILARANG menyertakan markdown ```json di luar objek JSON.

FORMAT OUTPUT WAJIB:
{format_json_str}

=== TEKS MATERI PEMBELAJARAN LENGKAP ===
{content_text}
"""
    return system_prompt, user_prompt


# =====================================================================
# Provider 1: Gemini (Google)
# =====================================================================
class GeminiProvider:
    name = "Gemini AI"

    def __init__(self):
        self.api_key = os.getenv("GEMINI_API_KEY", "").strip()
        self.model_name = os.getenv("GEMINI_MODEL", "gemini-3.6-flash").strip()

    def is_available(self) -> bool:
        return bool(self.api_key)

    def generate(self, content_text: str, n_pg: int, n_essay: int, segment_level: str) -> Optional[Dict[str, Any]]:
        if not self.is_available():
            raise ValueError("GEMINI_API_KEY belum disetel.")

        import google.generativeai as genai
        genai.configure(api_key=self.api_key)

        system_p, user_p = build_academic_prompt(content_text, n_pg, n_essay, segment_level)
        prompt = f"{system_p}\n\n{user_p}"

        # Coba daftar model prioritas jika model utama gagal
        candidate_models = [self.model_name, "gemini-3.6-flash", "gemini-flash-latest", "gemini-3.5-flash", "gemini-3.7-flash"]
        last_error = None

        for model_id in candidate_models:
            if not model_id:
                continue
            try:
                model = genai.GenerativeModel(model_id)
                response = model.generate_content(prompt)
                if response and response.text:
                    parsed = extract_json_robust(response.text)
                    if parsed and (parsed.get("pg_questions") or parsed.get("essay_questions")):
                        return parsed
            except Exception as e:
                last_error = e
                continue

        if last_error:
            raise last_error
        return None


# =====================================================================
# Provider 2: Qwen2.5-7B-Instruct (Hugging Face)
# =====================================================================
class QwenHFProvider:
    name = "Qwen2.5-7B-Instruct (Hugging Face)"

    def __init__(self):
        self.api_token = os.getenv("HF_API_TOKEN", "").strip()
        self.model_name = os.getenv("HF_MODEL_NAME", "Qwen/Qwen2.5-7B-Instruct").strip()

    def is_available(self) -> bool:
        return bool(self.api_token)

    def generate(self, content_text: str, n_pg: int, n_essay: int, segment_level: str) -> Optional[Dict[str, Any]]:
        if not self.is_available():
            raise ValueError("HF_API_TOKEN belum disetel.")

        from huggingface_hub import InferenceClient
        client = InferenceClient(model=self.model_name, token=self.api_token)

        system_p, user_p = build_academic_prompt(content_text, n_pg, n_essay, segment_level)
        messages = [
            {"role": "system", "content": system_p},
            {"role": "user", "content": user_p}
        ]

        try:
            response = client.chat.completions.create(
                model=self.model_name,
                messages=messages,
                max_tokens=4096,
                temperature=0.5,
                top_p=0.9,
                response_format={"type": "json_object"}
            )
        except Exception:
            response = client.chat.completions.create(
                model=self.model_name,
                messages=messages,
                max_tokens=4096,
                temperature=0.5,
                top_p=0.9,
            )

        raw_text = ""
        if hasattr(response, "choices") and response.choices:
            raw_text = response.choices[0].message.content or ""
        else:
            raw_text = str(response)

        return extract_json_robust(raw_text)


# =====================================================================
# Provider 3: Groq / xAI Grok
# =====================================================================
class GroqGrokProvider:
    name = "Groq / xAI Grok"

    def __init__(self):
        self.groq_api_key = os.getenv("GROQ_API_KEY", "").strip()
        self.grok_api_key = os.getenv("GROK_API_KEY", os.getenv("XAI_API_KEY", "")).strip()

    def is_available(self) -> bool:
        return bool(self.groq_api_key or self.grok_api_key)

    def generate(self, content_text: str, n_pg: int, n_essay: int, segment_level: str) -> Optional[Dict[str, Any]]:
        system_p, user_p = build_academic_prompt(content_text, n_pg, n_essay, segment_level)
        messages = [
            {"role": "system", "content": system_p},
            {"role": "user", "content": user_p}
        ]

        last_error = None

        # 1. Coba Groq API jika key tersedia
        if self.groq_api_key:
            try:
                res = requests.post(
                    "https://api.groq.com/openai/v1/chat/completions",
                    headers={"Authorization": f"Bearer {self.groq_api_key}", "Content-Type": "application/json"},
                    json={
                        "model": "llama-3.3-70b-versatile",
                        "messages": messages,
                        "temperature": 0.5,
                        "max_tokens": 4096,
                        "response_format": {"type": "json_object"}
                    },
                    timeout=45
                )
                if res.status_code == 200:
                    data = res.json()
                    content = data["choices"][0]["message"]["content"]
                    parsed = extract_json_robust(content)
                    if parsed:
                        return parsed
                else:
                    last_error = Exception(f"Groq API HTTP {res.status_code}: {res.text}")
            except Exception as e:
                last_error = e

        # 2. Coba xAI Grok API jika key tersedia
        if self.grok_api_key:
            for model_id in ["grok-2-latest", "grok-2-1212", "grok-beta"]:
                try:
                    res = requests.post(
                        "https://api.x.ai/v1/chat/completions",
                        headers={"Authorization": f"Bearer {self.grok_api_key}", "Content-Type": "application/json"},
                        json={
                            "model": model_id,
                            "messages": messages,
                            "temperature": 0.5,
                            "max_tokens": 4096
                        },
                        timeout=45
                    )
                    if res.status_code == 200:
                        data = res.json()
                        content = data["choices"][0]["message"]["content"]
                        parsed = extract_json_robust(content)
                        if parsed:
                            return parsed
                    else:
                        last_error = Exception(f"xAI Grok HTTP {res.status_code}: {res.text}")
                except Exception as e:
                    last_error = e

        if last_error:
            raise last_error
        return None


# =====================================================================
# Provider 4: DeepSeek
# =====================================================================
class DeepSeekProvider:
    name = "DeepSeek AI"

    def __init__(self):
        self.api_key = os.getenv("DEEPSEEK_API_KEY", "").strip()
        self.model_name = os.getenv("DEEPSEEK_MODEL", "deepseek-chat").strip()

    def is_available(self) -> bool:
        return bool(self.api_key)

    def generate(self, content_text: str, n_pg: int, n_essay: int, segment_level: str) -> Optional[Dict[str, Any]]:
        if not self.is_available():
            raise ValueError("DEEPSEEK_API_KEY belum disetel.")

        system_p, user_p = build_academic_prompt(content_text, n_pg, n_essay, segment_level)
        messages = [
            {"role": "system", "content": system_p},
            {"role": "user", "content": user_p}
        ]

        res = requests.post(
            "https://api.deepseek.com/v1/chat/completions",
            headers={"Authorization": f"Bearer {self.api_key}", "Content-Type": "application/json"},
            json={
                "model": self.model_name,
                "messages": messages,
                "temperature": 0.5,
                "max_tokens": 4096,
                "response_format": {"type": "json_object"}
            },
            timeout=50
        )

        if res.status_code == 200:
            data = res.json()
            content = data["choices"][0]["message"]["content"]
            return extract_json_robust(content)
        else:
            raise Exception(f"DeepSeek API HTTP {res.status_code}: {res.text}")


# =====================================================================
# Cascading Multi-Provider Master Generator
# =====================================================================
class CascadeQuestionGenerator:
    """
    Eksekutor generator soal dengan hierarki berjenjang:
    1. Gemini AI (Tier 1)
    2. Qwen2.5-7B-Instruct via Hugging Face (Tier 2)
    3. DeepSeek AI (Tier 3)
    4. Groq / xAI Grok (Tier 4)
    5. KeyBERT + SentenceTransformer (Lokal - Tier 5)
    """

    def __init__(self):
        self.providers = [
            GeminiProvider(),
            QwenHFProvider(),
            DeepSeekProvider(),
            GroqGrokProvider()
        ]

    def generate_for_segment(
        self,
        content_text: str,
        segment_level: str = "subbab",
        custom_pg: Optional[int] = None,
        custom_essay: Optional[int] = None
    ) -> Dict[str, Any]:
        level_key = segment_level.lower()
        quota = SEGMENT_QUOTA.get(level_key, {"pg": 4, "essay": 1})
        
        total_pg_target = max(0, int(custom_pg)) if custom_pg is not None else quota["pg"]
        total_essay_target = max(0, int(custom_essay)) if custom_essay is not None else quota["essay"]
        total_combined = total_pg_target + total_essay_target

        all_pg: List[PGQuestionItem] = []
        all_essay: List[EssayQuestionItem] = []
        provider_used_name = ""

        # Bagi batch jika kuota gabungan sangat besar (> 15) agar prompt dan token output LLM tidak terpotong
        if total_combined > 15:
            half_pg = total_pg_target // 2
            half_essay = total_essay_target // 2
            batches = [
                {"pg": half_pg, "essay": half_essay},
                {"pg": total_pg_target - half_pg, "essay": total_essay_target - half_essay}
            ]
            batches = [b for b in batches if (b["pg"] > 0 or b["essay"] > 0)]
        else:
            batches = [{"pg": total_pg_target, "essay": total_essay_target}]

        for batch_idx, batch in enumerate(batches):
            batch_success = False

            # Coba setiap provider sesuai hierarki
            for provider in self.providers:
                if not provider.is_available():
                    continue

                try:
                    logger.info(f"[AI Cascade] Mencoba generate soal dengan {provider.name} (Batch {batch_idx+1})...")
                    parsed = provider.generate(content_text, batch["pg"], batch["essay"], segment_level)

                    if parsed and (parsed.get("pg_questions") or parsed.get("essay_questions")):
                        # Parse PG Questions
                        for q in parsed.get("pg_questions", []):
                            q_text = q.get("question_text", "").strip()
                            options = q.get("options", [])
                            correct = q.get("correct_option", "A").strip().upper()
                            if correct and len(correct) > 1:
                                correct = correct[0]
                            if q_text and len(options) >= 2:
                                all_pg.append(PGQuestionItem(
                                    question_text=q_text,
                                    options=options,
                                    correct_option=correct,
                                    explanation=q.get("explanation")
                                ))

                        # Parse Essay Questions
                        for q in parsed.get("essay_questions", []):
                            q_text = q.get("question_text", "").strip()
                            ans_key = q.get("answer_key", "").strip()
                            if q_text and ans_key:
                                all_essay.append(EssayQuestionItem(
                                    question_text=q_text,
                                    answer_key=ans_key,
                                    explanation=q.get("explanation")
                                ))

                        logger.info(f"[AI Cascade] BERHASIL generate via {provider.name}!")
                        provider_used_name = provider.name
                        batch_success = True
                        break
                    else:
                        logger.warning(f"[AI Cascade] {provider.name} menghasilkan output kosong atau tidak valid.")
                except Exception as e:
                    logger.warning(f"[AI Cascade] {provider.name} gagal/limit: {e}. Beralih ke provider berikutnya...")
                    continue

            if not batch_success:
                logger.warning(f"[AI Cascade] Seluruh cloud AI provider gagal untuk Batch {batch_idx+1}.")

        return {
            "segment_level": segment_level,
            "target_pg": total_pg_target,
            "generated_pg": len(all_pg),
            "pg_questions": all_pg,
            "target_essay": total_essay_target,
            "generated_essay": len(all_essay),
            "essay_questions": all_essay,
            "model_used": provider_used_name or "Cloud AI Cascaded"
        }


# Singleton Helper
_cascade_generator_instance = None

def get_cascade_question_generator() -> CascadeQuestionGenerator:
    global _cascade_generator_instance
    if _cascade_generator_instance is None:
        _cascade_generator_instance = CascadeQuestionGenerator()
    return _cascade_generator_instance
