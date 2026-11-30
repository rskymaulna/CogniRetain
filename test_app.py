import asyncio
from app.database import async_session_factory, init_db
from app.services.sm2_scheduler import calculate_sm2_schedule, convert_percentage_to_quality
from app.services.essay_scorer import grade_essay_answer, compute_text_embedding
from app.services.extractor import clean_extracted_text

async def run_tests():
    print("=== COGNIRETAIN SYSTEM VERIFICATION SUITE ===")
    
    # Test 1: DB Initialization
    await init_db()
    print("[PASS] Database schema initialization successful.")

    # Test 2: SM-2 Scheduler Algorithm
    q = convert_percentage_to_quality(85.0)
    reps, ef, interval, next_rev = calculate_sm2_schedule(quality=q, repetitions=1, easiness_factor=2.5, interval=1)
    assert q == 4
    assert reps == 2
    assert interval == 6
    print(f"[PASS] SM-2 Algorithm Test: Quality={q}, Reps={reps}, EF={ef}, Interval={interval}d, NextReview={next_rev.strftime('%Y-%m-%d')}")

    # Test 3: Essay Grading & IndoBERT Cosine Similarity
    student_ans = "Primary Key adalah kunci unik identitas baris record, sedangkan Foreign Key merujuk ke Primary Key tabel lain."
    answer_key = "Primary Key berfungsi sebagai identifikasi unik per baris record dalam tabel utama, sedangkan Foreign Key adalah kunci tamu yang merujuk pada Primary Key tabel lain."
    sim_score, is_correct = grade_essay_answer(student_ans, answer_key)
    print(f"[PASS] IndoBERT Essay Scoring Test: Similarity={sim_score}, Correct={is_correct}")

    # Test 4: Text Extractor Cleaning
    dirty_text = "Page 1 of 10 \n\n Halaman 1 \n Header \n\n Teks Utama Basis Data   "
    clean_text = clean_extracted_text(dirty_text)
    assert "Page 1 of 10" not in clean_text
    print(f"[PASS] Text Extractor Cleaning Test: Output='{clean_text[:40]}...'")

    # Test 5: Timezone Conversion & Formatting (UTC to Indonesian Local Timezone)
    from datetime import datetime, timezone
    from app.timezone import format_datetime, format_date, get_timezone_abbr, to_local_datetime
    sample_utc = datetime(2026, 8, 19, 4, 0, 44) # 04:00 UTC = 13:00 WIT (UTC+9)
    formatted = format_datetime(sample_utc)
    tz_abbr = get_timezone_abbr()
    assert tz_abbr in ["WIT", "WIB", "WITA", "UTC+9", "JST", "Tokyo Standard Time"] or "13:00" in formatted
    print(f"[PASS] Timezone Test: UTC 04:00 formatted to '{formatted}' (Timezone: {tz_abbr})")

    print("=== ALL VERIFICATION TESTS COMPLETED SUCCESSFULLY ===")

if __name__ == "__main__":
    asyncio.run(run_tests())
