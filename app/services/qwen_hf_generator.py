"""
qwen_hf_generator.py
====================
Generasi soal Pilihan Ganda (PG) & Esai menggunakan model
Qwen/Qwen2.5-7B-Instruct yang berjalan via Hugging Face Inference API.

Mendukung kuota berjenjang (FR-23):
- Subbab: 10 Soal PG & 5 Soal Esai
- Bab:    15 Soal PG & 7 Soal Esai
- Modul:  30 Soal PG & 10 Soal Esai
"""

import os
import re
import json
import logging
from typing import Dict, Any, List, Optional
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

DEFAULT_HF_MODEL = "Qwen/Qwen2.5-7B-Instruct"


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


class QwenHFQuestionGenerator:
    def __init__(self, api_token: Optional[str] = None, model_name: Optional[str] = None):
        self.api_token = api_token or os.getenv("HF_API_TOKEN") or ""
        self.model_name = model_name or os.getenv("HF_MODEL_NAME") or DEFAULT_HF_MODEL
        self._client = None

    @property
    def client(self):
        if self._client is None:
            from huggingface_hub import InferenceClient
            token = self.api_token.strip() if self.api_token else None
            self._client = InferenceClient(model=self.model_name, token=token)
        return self._client

    def is_configured(self) -> bool:
        """Memeriksa apakah HF_API_TOKEN telah disetel."""
        return bool(self.api_token and self.api_token.strip())

    def _extract_balanced_objects(self, text: str) -> List[str]:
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

    def _extract_json(self, text: str) -> Optional[Dict[str, Any]]:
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

        # 3. Potong ke substring antara { pertama dan } terakhir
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

        # 4. Perbaikan sintaks umum JSON (trailing comma, unquoted keys)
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
            for obj_str in self._extract_balanced_objects(pg_section):
                try:
                    obj = json.loads(obj_str, strict=False)
                    if "question_text" in obj and "options" in obj and "correct_option" in obj:
                        pg_list.append(obj)
                        continue
                except Exception:
                    pass
                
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
            for obj_str in self._extract_balanced_objects(essay_section):
                try:
                    obj = json.loads(obj_str, strict=False)
                    if "question_text" in obj and "answer_key" in obj:
                        essay_list.append(obj)
                        continue
                except Exception:
                    pass
                
                q_m = re.search(r'"question_text"\s*:\s*"(.*?)"', obj_str, re.DOTALL)
                ans_m = re.search(r'"answer_key"\s*:\s*"(.*?)"', obj_str, re.DOTALL)
                if q_m and ans_m:
                    essay_list.append({
                        "question_text": q_m.group(1).strip(),
                        "answer_key": ans_m.group(1).strip()
                    })

        # Jika section parsing tidak menemukan apa-apa, parse semua balanced objects di cleaned
        if not pg_list and not essay_list:
            for obj_str in self._extract_balanced_objects(cleaned):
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
            logger.info(f"Ekstraktor sukses mengekstrak {len(pg_list)} PG dan {len(essay_list)} Esai dari respons Qwen.")
            return {
                "pg_questions": pg_list,
                "essay_questions": essay_list
            }

        logger.warning(f"Gagal mem-parse JSON Qwen. Cuplikan respons (150 char):\n{cleaned[:150]}")
        return None

    def _build_prompt(self, content_text: str, n_pg: int, n_essay: int, segment_level: str) -> List[Dict[str, str]]:
        system_prompt = (
            "Anda adalah pakar pembuat soal ujian akademik berbasis pengujian ingatan faktual (Factual Active Recall & Retrieval Practice). "
            "Tugas utama Anda adalah membuat pasangan butir soal dan kunci jawaban yang 100% MENGUJI INGATAN MAHASISWA terhadap fakta, definisi, "
            "dan konsep yang TERTULIS SECARA EKSPLISIT di dalam teks materi yang diberikan. "
            "Keluarkan output HANYA dalam format JSON baku murni tanpa teks pengantar atau penutup."
        )

        targets = []
        format_sections = []
        
        if n_pg > 0:
            targets.append(f"- Wajib buat TEPAT {n_pg} butir soal Pilihan Ganda (PG) di dalam array `pg_questions`")
            format_sections.append('''  "pg_questions": [
    {
      "question_text": "Pertanyaan pilihan ganda penguji ingatan fakta materi...",
      "options": [
        "A. Opsi jawaban A",
        "B. Opsi jawaban B",
        "C. Opsi jawaban C",
        "D. Opsi jawaban D"
      ],
      "correct_option": "A",
      "explanation": "Kutipan kalimat fakta eksplisit dari materi"
    }
  ]''')
        else:
            targets.append("- JANGAN BUAT SOAL PILIHAN GANDA (Array `pg_questions` harus bernilai array kosong `[]`)")
            format_sections.append('  "pg_questions": []')

        if n_essay > 0:
            targets.append(f"- Wajib buat TEPAT {n_essay} butir soal Esai di dalam array `essay_questions`")
            format_sections.append('''  "essay_questions": [
    {
      "question_text": "Berdasarkan materi, sebutkan/jelaskan [Fakta/Konsep]...",
      "answer_key": "Kunci jawaban ringkas dan padat (1-2 kalimat fokus, maks 20-45 kata) yang langsung menjawab inti pertanyaan...",
      "explanation": "Kutipan kalimat/paragraf rujukan dari teks materi"
    }
  ]''')
        else:
            targets.append("- JANGAN BUAT SOAL ESAI (Array `essay_questions` harus bernilai array kosong `[]`)")
            format_sections.append('  "essay_questions": []')

        target_rules_str = "\n".join(targets)
        format_json_str = "{\n" + ",\n".join(format_sections) + "\n}"

        user_prompt = f"""Bacalah dengan teliti teks materi pembelajaran berikut. Buatlah butir soal ujian yang berfokus MENGUJI DAYA INGAT (Factual Memory Recall) mahasiswa terhadap apa yang baru saja dibaca.

Tingkat Segmen Materi: {segment_level.upper()}
Target Jumlah Soal (WAJIB DIPENUHI PERSIS):
{target_rules_str}

=====================================================================
PRINSIP UTAMA: PENGUJIAN INGATAN FAKTUAL & JAWABAN EKSPLISIT (FACTUAL RETRIEVAL)
=====================================================================
1. FOKUS MENGUJI INGATAN, BUKAN INTERPRETASI BEBAS:
   - Soal bertujuan menguji apakah mahasiswa mengingat informasi dan fakta penting yang ada di dalam teks materi yang baru dibacanya.
   - JAWABAN DARI SETIAP SOAL HARUS TERTULIS SECARA EKSPLISIT DI DALAM TEKS MATERI.
   - Setiap butir soal dan kunci jawaban merupakan pasangan langsung dari kalimat/paragraf fakta di dalam materi.

2. KETENTUAN KHUSUS SOAL ESAI & KUNCI JAWABAN (RINGKAS & EKSPLISIT):
   - Buat pertanyaan esai yang menguji ingatan mahasiswa terhadap definisi, istilah, daftar komponen, fungsi, tahapan, atau perbandingan yang tertulis eksplisit di materi.
   - KUNCI JAWABAN (`answer_key`): WAJIB RINGKAS, PADAT, dan LANGSUNG KE POIN INTI (Maksimal 1-2 kalimat fokus, atau 20 sampai 45 kata).
   - DILARANG membuat kunci jawaban yang bertele-tele atau terlalu panjang.

3. KETENTUAN KHUSUS SOAL PILIHAN GANDA (PG):
   - Pertanyaan menguji ingatan terhadap fakta, definisi, istilah kunci, atau pernyataan tertentu yang ada di materi.
   - Kunci jawaban yang benar (`correct_option`: 'A', 'B', 'C', atau 'D') harus merupakan fakta yang tertulis jelas di dalam materi.

4. ATURAN SINTAKS JSON:
   - Gunakan tanda kutip ganda (\") HANYA untuk nama properti dan nilai string JSON.
   - Jika ada istilah atau nama kutipan di dalam pertanyaan/opsi/kunci jawaban, gunakan tanda kutip tunggal (') contoh: 'DBMS' atau 'Relational'.
   - JANGAN sertakan format markdown atau teks di luar objek JSON.

FORMAT OUTPUT WAJIB:
{format_json_str}

=== TEKS MATERI PEMBELAJARAN (SUMBER RUJUKAN EKSPLISIT TUNGGAL) ===
{content_text}
"""
        return [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt}
        ]

    def _call_qwen_inference(self, messages: List[Dict[str, str]], max_tokens: int = 4096) -> str:
        """Memanggil Hugging Face Inference API menggunakan InferenceClient."""
        try:
            # Coba request dengan response_format json_object terlebih dahulu
            try:
                response = self.client.chat.completions.create(
                    model=self.model_name,
                    messages=messages,
                    max_tokens=max_tokens,
                    temperature=0.5,
                    top_p=0.9,
                    response_format={"type": "json_object"}
                )
            except Exception as e_json:
                logger.debug(f"Panggilan dengan response_format json_object gagal ({e_json}), beralih ke format standar...")
                response = self.client.chat.completions.create(
                    model=self.model_name,
                    messages=messages,
                    max_tokens=max_tokens,
                    temperature=0.5,
                    top_p=0.9,
                )

            if hasattr(response, "choices") and response.choices:
                return response.choices[0].message.content or ""
            return str(response)
        except Exception as e:
            logger.error(f"Error memanggil Hugging Face Inference API ({self.model_name}): {e}")
            raise e

    def generate_for_segment(
        self,
        content_text: str,
        segment_level: str = "subbab",
        custom_pg: Optional[int] = None,
        custom_essay: Optional[int] = None
    ) -> Dict[str, Any]:
        """
        Menghasilkan soal PG dan Esai untuk suatu segmen materi menggunakan Qwen2.5-7B-Instruct.
        """
        level_key = segment_level.lower()
        quota = SEGMENT_QUOTA.get(level_key, {"pg": 4, "essay": 1})
        total_pg_target = max(0, int(custom_pg)) if custom_pg is not None else quota["pg"]
        total_essay_target = max(0, int(custom_essay)) if custom_essay is not None else quota["essay"]
        total_combined = total_pg_target + total_essay_target

        all_pg: List[PGQuestionItem] = []
        all_essay: List[EssayQuestionItem] = []

        # Tentukan batching jika kuota besar (> 15)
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
            messages = self._build_prompt(content_text, batch["pg"], batch["essay"], segment_level)
            raw_response = self._call_qwen_inference(messages, max_tokens=3800)
            parsed = self._extract_json(raw_response)

            if parsed:
                # Parse PG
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

                # Parse Essay
                for q in parsed.get("essay_questions", []):
                    q_text = q.get("question_text", "").strip()
                    ans_key = q.get("answer_key", "").strip()
                    if q_text and ans_key:
                        all_essay.append(EssayQuestionItem(
                            question_text=q_text,
                            answer_key=ans_key,
                            explanation=q.get("explanation")
                        ))
            else:
                logger.warning(f"Gagal mem-parse JSON output batch {batch_idx+1} dari Qwen HF.")

        return {
            "segment_level": segment_level,
            "target_pg": total_pg_target,
            "generated_pg": len(all_pg),
            "pg_questions": all_pg,
            "target_essay": total_essay_target,
            "generated_essay": len(all_essay),
            "essay_questions": all_essay,
            "model_used": f"Hugging Face: {self.model_name}"
        }


# Singleton helper instance
_qwen_generator_instance = None

def get_qwen_hf_generator() -> QwenHFQuestionGenerator:
    global _qwen_generator_instance
    if _qwen_generator_instance is None:
        _qwen_generator_instance = QwenHFQuestionGenerator()
    return _qwen_generator_instance
