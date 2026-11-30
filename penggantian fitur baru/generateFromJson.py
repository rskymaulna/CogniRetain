"""
generate_from_json.py
======================
Jembatan antara hasil segmentasi (draft JSON dari segmentation.py) dan
question_generation.py.

Alur:
  1. Baca file draft JSON hasil segmentation.py
     (mis. storage/staging/segmentation/modul_x_draft.json)
  2. Susun content_text TERAGREGASI per level, mengikuti aturan FR-19B/FR-19C:
       - Subbab : content_text apa adanya
       - Bab    : concat (teks langsung di bawah heading Bab, jika ada)
                  + concat seluruh Subbab di dalamnya
       - Modul  : concat seluruh Bab (di luar "_pendahuluan")
  3. Panggil LightweightQuestionGenerator untuk tiap level yang diminta
  4. Simpan hasil sebagai draft JSON soal, mengikuti pola staging yang sama
     (storage/staging/questions/{nama}_questions_draft.json)

Penggunaan:
    python generate_from_json.py storage/staging/segmentation/sample_materi_draft.json
    python generate_from_json.py storage/staging/segmentation/sample_materi_draft.json --level modul
"""

import argparse
import json
import os
from typing import Dict, List

from question_generation import LightweightQuestionGenerator


def load_structure_json(path: str) -> dict:
    if not os.path.isfile(path):
        raise FileNotFoundError(f"File draft JSON tidak ditemukan: {path}")
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def build_aggregated_texts(structure: dict) -> Dict:
    """
    Susun content_text teragregasi per level dari struktur hasil segmentasi.
    Key "_pendahuluan" (teks sebelum Bab pertama) SENGAJA tidak diikutkan --
    itu bukan bagian dari struktur kurikulum (Bab/Subbab) dan perlu ditinjau
    manual oleh Dosen (digabung ke Bab/Subbab yang sesuai, atau dibuang jika
    memang cuma kata pengantar) sebelum ada di alur generate soal.
    """
    bab_entries = {k: v for k, v in structure.items() if k != "_pendahuluan"}

    result = {"subbab": [], "bab": [], "modul_text": ""}
    modul_parts = []

    for bab_title, content in bab_entries.items():
        bab_direct_text = content.get("text", "") or ""
        subbab_list = content.get("subbab", [])

        subbab_texts = []
        for sub in subbab_list:
            result["subbab"].append({
                "bab_title": bab_title,
                "subbab_title": sub["title"],
                "content_text": sub["text"],
            })
            subbab_texts.append(sub["text"])

        bab_aggregated = bab_direct_text + "\n".join(subbab_texts)
        result["bab"].append({
            "bab_title": bab_title,
            "content_text": bab_aggregated,
        })
        modul_parts.append(bab_aggregated)

    result["modul_text"] = "\n".join(modul_parts)
    return result


def _serialize(result: dict) -> dict:
    """Ubah dataclass PGQuestion/EssayQuestion jadi dict biasa agar bisa di-JSON-kan."""
    return {
        "target_pg": result["target_pg"],
        "generated_pg": result["generated_pg"],
        "pg_questions": [
            {"question_text": q.question_text, "options": q.options, "correct_option": q.correct_option}
            for q in result["pg_questions"]
        ],
        "target_essay": result["target_essay"],
        "generated_essay": result["generated_essay"],
        "essay_questions": [
            {"question_text": q.question_text, "answer_key": q.answer_key, "keywords_used": q.keywords_used}
            for q in result["essay_questions"]
        ],
    }


def main(json_path: str, levels: List[str]):
    structure = load_structure_json(json_path)
    aggregated = build_aggregated_texts(structure)

    if "_pendahuluan" in structure:
        print("Catatan: ditemukan '_pendahuluan' (teks sebelum Bab pertama) di draft.\n"
              "Bagian ini TIDAK diikutkan generate soal -- perlu ditinjau manual oleh\n"
              "Dosen (digabungkan ke Bab/Subbab yang sesuai) sebelum finalisasi struktur.\n")

    if not aggregated["bab"]:
        print("Tidak ada Bab/Subbab terdeteksi di draft ini -- tidak ada yang bisa digenerate.")
        return

    print("Memuat model embedding untuk generasi soal (sekali saja, mungkin unduh dari HuggingFace)...")
    generator = LightweightQuestionGenerator()
    print("Model siap.\n")

    output = {"source_draft": json_path, "subbab": [], "bab": [], "modul": None}

    if "subbab" in levels:
        for item in aggregated["subbab"]:
            print(f"Generate soal Subbab: {item['subbab_title']}")
            result = generator.generate_for_segment(item["content_text"], "subbab")
            output["subbab"].append({**item, "questions": _serialize(result)})

    if "bab" in levels:
        for item in aggregated["bab"]:
            print(f"Generate soal Bab: {item['bab_title']}")
            result = generator.generate_for_segment(item["content_text"], "bab")
            output["bab"].append({**item, "questions": _serialize(result)})

    if "modul" in levels:
        print("Generate soal Modul (keseluruhan materi)")
        result = generator.generate_for_segment(aggregated["modul_text"], "modul")
        output["modul"] = {"content_text": aggregated["modul_text"], "questions": _serialize(result)}

    base_name = os.path.splitext(os.path.basename(json_path))[0].replace("_draft", "")
    out_path = f"storage/staging/questions/{base_name}_questions_draft.json"
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(output, f, ensure_ascii=False, indent=2)

    print(f"\nDraf soal disimpan ke: {out_path}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Generate soal PG & Esai dari draft JSON hasil segmentation.py"
    )
    parser.add_argument("json_path", help="Path ke file draft JSON "
                                           "(mis. storage/staging/segmentation/xxx_draft.json)")
    parser.add_argument(
        "--level", choices=["subbab", "bab", "modul"], action="append",
        help="Level yang mau digenerate (bisa diulang, mis. --level subbab --level modul). "
             "Default: subbab & bab (modul tidak diikutkan kecuali diminta eksplisit, "
             "karena teksnya paling panjang -> paling lama diproses)."
    )
    args = parser.parse_args()

    levels = args.level or ["subbab", "bab"]
    main(args.json_path, levels)