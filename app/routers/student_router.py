import os
import shutil
import json
import time
import re
import random
import urllib.parse
from datetime import datetime
from typing import Optional, List
from fastapi import APIRouter, Depends, Request, Form, UploadFile, File, HTTPException, status
from fastapi.responses import HTMLResponse, RedirectResponse, JSONResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy import select, func, update, and_, delete, or_
from sqlalchemy.orm import selectinload
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models import (
    User, Kelas, MahasiswaKelas, MataKuliah, Perkuliahan,
    Module, Chapter, Subchapter, Question, QuizAttempt, TestAttempt, Schedule, Reflection,
    Tugas, PengumpulanTugas
)
from app.auth import require_role, get_current_active_user
from app.services.essay_scorer import grade_essay_answer
from app.services.sm2_scheduler import calculate_sm2_schedule, convert_percentage_to_quality
from app.timezone import register_timezone_filters, to_local_datetime, format_datetime, format_date, is_within_schedule, get_remaining_schedule_minutes

router = APIRouter(prefix="/student", tags=["Mahasiswa Workspace"])
templates = Jinja2Templates(directory="app/templates")
register_timezone_filters(templates)

student_only = require_role(["mahasiswa"])
SUBMISSION_DIR = os.path.join("storage", "submissions")
os.makedirs(SUBMISSION_DIR, exist_ok=True)

# MODE PENGUJIAN / TESTING RULE TOGGLE:
# Jika True: Lulus atau tidak lulus ujian subbab (< 70), mahasiswa TETAP DAPAT melanjutkan ke materi/ujian berikutnya.
# Ubah ke False (atau set BYPASS_EXAM_PROGRESSION=false di .env) untuk mengaktifkan kembali aturan ketat produksi (wajib >= 70).
BYPASS_EXAM_PROGRESSION = os.getenv("BYPASS_EXAM_PROGRESSION", "false").lower() in ("true", "1", "yes")

async def filter_and_cleanup_orphan_schedules(db: AsyncSession, schedules: List[Schedule]) -> List[Schedule]:
    """
    Memfilter jadwal Spaced Repetition yang valid dan otomatis menghapus jadwal (orphan)
    jika modul, bab, atau subbab terkait sudah dihapus oleh dosen, serta melampirkan metadata judul & matkul.
    """
    if not schedules:
        return []
    valid_schedules = []
    orphan_ids = []

    for sch in schedules:
        title = None
        course_name = "Mata Kuliah"
        if sch.segment_level in ("subchapter", "pretest"):
            res_stmt = select(Subchapter).options(
                selectinload(Subchapter.chapter).selectinload(Chapter.module).selectinload(Module.perkuliahan).selectinload(Perkuliahan.mata_kuliah)
            ).where(Subchapter.id == sch.segment_ref_id)
            sub = (await db.execute(res_stmt)).scalar_one_or_none()
            if sub and sub.chapter and sub.chapter.module:
                prefix = f"{sub.order_number}. " if sch.segment_level == "subchapter" else "Pretest: "
                title = f"{prefix}{sub.title}"
                if sub.chapter.module.perkuliahan and sub.chapter.module.perkuliahan.mata_kuliah:
                    course_name = sub.chapter.module.perkuliahan.mata_kuliah.name
        elif sch.segment_level == "chapter":
            res_stmt = select(Chapter).options(
                selectinload(Chapter.module).selectinload(Module.perkuliahan).selectinload(Perkuliahan.mata_kuliah)
            ).where(Chapter.id == sch.segment_ref_id)
            chap = (await db.execute(res_stmt)).scalar_one_or_none()
            if chap and chap.module:
                title = f"Bab {chap.order_number}: {chap.title}"
                if chap.module.perkuliahan and chap.module.perkuliahan.mata_kuliah:
                    course_name = chap.module.perkuliahan.mata_kuliah.name
        elif sch.segment_level == "module":
            res_stmt = select(Module).options(
                selectinload(Module.perkuliahan).selectinload(Perkuliahan.mata_kuliah)
            ).where(Module.id == sch.segment_ref_id)
            mod = (await db.execute(res_stmt)).scalar_one_or_none()
            if mod:
                title = f"Modul: {mod.title}"
                if mod.perkuliahan and mod.perkuliahan.mata_kuliah:
                    course_name = mod.perkuliahan.mata_kuliah.name

        if title:
            sch.segment_title = title
            sch.course_name = course_name
            valid_schedules.append(sch)
        else:
            orphan_ids.append(sch.id)

    if orphan_ids:
        await db.execute(delete(Schedule).where(Schedule.id.in_(orphan_ids)))
        await db.commit()

    return valid_schedules

async def cleanup_orphan_test_attempts(db: AsyncSession, student_id: Optional[str] = None) -> None:
    """
    Membersihkan rekam jejak TestAttempt yang merujuk pada modul, bab, atau subbab yang sudah tidak ada di database.
    """
    stmt = select(TestAttempt)
    if student_id:
        stmt = stmt.where(TestAttempt.student_id == student_id)
    attempts = (await db.execute(stmt)).scalars().all()
    if not attempts:
        return

    sub_ids = [a.segment_ref_id for a in attempts if a.segment_level in ("subchapter", "pretest")]
    chap_ids = [a.segment_ref_id for a in attempts if a.segment_level == "chapter"]
    mod_ids = [a.segment_ref_id for a in attempts if a.segment_level == "module"]

    existing_subs = set((await db.execute(select(Subchapter.id).where(Subchapter.id.in_(sub_ids)))).scalars().all()) if sub_ids else set()
    existing_chaps = set((await db.execute(select(Chapter.id).where(Chapter.id.in_(chap_ids)))).scalars().all()) if chap_ids else set()
    existing_mods = set((await db.execute(select(Module.id).where(Module.id.in_(mod_ids)))).scalars().all()) if mod_ids else set()

    orphan_attempt_ids = []
    for a in attempts:
        if a.segment_level in ("subchapter", "pretest") and a.segment_ref_id not in existing_subs:
            orphan_attempt_ids.append(a.id)
        elif a.segment_level == "chapter" and a.segment_ref_id not in existing_chaps:
            orphan_attempt_ids.append(a.id)
        elif a.segment_level == "module" and a.segment_ref_id not in existing_mods:
            orphan_attempt_ids.append(a.id)

    if orphan_attempt_ids:
        await db.execute(delete(TestAttempt).where(TestAttempt.id.in_(orphan_attempt_ids)))
        await db.commit()

async def verify_student_segment_access(db: AsyncSession, student_id: str, segment_level: str, segment_ref_id: int) -> bool:
    """Verifikasi apakah mahasiswa terdaftar di kelas perkuliahan pemilik segmen materi/kuis ini (Anti-IDOR)."""
    kelas_id = None
    if segment_level in ["subchapter", "pretest"]:
        stmt = select(Subchapter).options(
            selectinload(Subchapter.chapter).selectinload(Chapter.module).selectinload(Module.perkuliahan)
        ).where(Subchapter.id == segment_ref_id)
        sub = (await db.execute(stmt)).scalar_one_or_none()
        if sub and sub.chapter and sub.chapter.module and sub.chapter.module.perkuliahan:
            kelas_id = sub.chapter.module.perkuliahan.kelas_id
    elif segment_level == "chapter":
        stmt = select(Chapter).options(
            selectinload(Chapter.module).selectinload(Module.perkuliahan)
        ).where(Chapter.id == segment_ref_id)
        chap = (await db.execute(stmt)).scalar_one_or_none()
        if chap and chap.module and chap.module.perkuliahan:
            kelas_id = chap.module.perkuliahan.kelas_id
    elif segment_level == "module":
        stmt = select(Module).options(
            selectinload(Module.perkuliahan)
        ).where(Module.id == segment_ref_id)
        mod = (await db.execute(stmt)).scalar_one_or_none()
        if mod and mod.perkuliahan:
            kelas_id = mod.perkuliahan.kelas_id
            
    if not kelas_id:
        return False
        
    e_stmt = select(MahasiswaKelas).where(
        MahasiswaKelas.mahasiswa_id == student_id,
        MahasiswaKelas.kelas_id == kelas_id
    )
    return bool((await db.execute(e_stmt)).scalar_one_or_none())

async def get_student_due_schedules(db: AsyncSession, student_id: str) -> List[Schedule]:
    """
    Mengambil daftar jadwal Spaced Repetition yang telah jatuh tempo (next_review <= now)
    milik mahasiswa, lengkap dengan judul segmen & mata kuliah, serta membersihkan orphan records.
    """
    now = datetime.utcnow()
    schedules_stmt = (
        select(Schedule)
        .where(
            and_(
                Schedule.student_id == student_id,
                Schedule.next_review <= now
            )
        )
        .order_by(Schedule.next_review.asc())
    )
    due_schedules_raw = (await db.execute(schedules_stmt)).scalars().all()
    return await filter_and_cleanup_orphan_schedules(db, due_schedules_raw)

async def get_student_active_in_class_task(db: AsyncSession, student_id: str) -> Optional[dict]:
    """
    Mengecek apakah mahasiswa memiliki tugas aktif sesi perkuliahan (in-class task)
    yang saat ini jadwal mata kuliahnya sedang berlangsung dan mahasiswa belum mengumpulkannya.
    """
    e_stmt = select(MahasiswaKelas.kelas_id).where(MahasiswaKelas.mahasiswa_id == student_id)
    kelas_ids = (await db.execute(e_stmt)).scalars().all()
    if not kelas_ids:
        return None

    p_stmt = (
        select(Perkuliahan)
        .where(Perkuliahan.kelas_id.in_(kelas_ids))
        .options(
            selectinload(Perkuliahan.mata_kuliah),
            selectinload(Perkuliahan.lecturer),
            selectinload(Perkuliahan.kelas),
            selectinload(Perkuliahan.tugas_list).selectinload(Tugas.pengumpulan_list),
            selectinload(Perkuliahan.modules).selectinload(Module.chapters).selectinload(Chapter.subchapters)
        )
    )
    perkuliahans = (await db.execute(p_stmt)).scalars().all()

    for p in perkuliahans:
        if is_within_schedule(p.hari, p.jam_mulai, p.jam_selesai):
            for t in p.tugas_list:
                if getattr(t, 'is_in_class', False):
                    has_submitted = any(sub.mahasiswa_id == student_id for sub in t.pengumpulan_list)
                    if not has_submitted:
                        rem_min = get_remaining_schedule_minutes(p.jam_selesai)
                        first_sub_id = None
                        if t.segment_ref_id and (t.segment_level == 'subchapter' or not t.segment_level):
                            first_sub_id = t.segment_ref_id
                        elif p.modules:
                            for m in p.modules:
                                for c in m.chapters:
                                    if c.subchapters:
                                        first_sub_id = c.subchapters[0].id
                                        break
                                if first_sub_id:
                                    break

                        return {
                            "id": t.id,
                            "judul": t.judul,
                            "deskripsi": t.deskripsi,
                            "perkuliahan_id": p.id,
                            "course_name": p.mata_kuliah.name if p.mata_kuliah else "Mata Kuliah",
                            "course_code": p.mata_kuliah.kode_mk if p.mata_kuliah else "",
                            "lecturer_name": p.lecturer.full_name if p.lecturer else p.lecturer_id,
                            "kelas_name": p.kelas.name if p.kelas else "",
                            "hari": p.hari,
                            "jam_mulai": p.jam_mulai,
                            "jam_selesai": p.jam_selesai,
                            "remaining_minutes": rem_min,
                            "deadline": t.deadline.isoformat() if t.deadline else None,
                            "target_materi_url": f"/student/materi/{first_sub_id}" if first_sub_id else f"/student/kelas/{p.id}"
                        }
    return None

@router.get("/profile")
async def student_profile_redirect(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(student_only)
):
    active_in_class_task = await get_student_active_in_class_task(db, current_user.id)
    if active_in_class_task:
        return RedirectResponse(url="/student/dashboard", status_code=303)
    due_schedules = await get_student_due_schedules(db, current_user.id)
    if due_schedules:
        return RedirectResponse(url="/student/dashboard", status_code=303)
    return RedirectResponse(url=f"/admin/users/{current_user.id}/profile", status_code=302)

# --- 1. DASHBOARD ---
@router.get("/dashboard", response_class=HTMLResponse)
@router.post("/dashboard", response_class=HTMLResponse)
async def student_dashboard(
    request: Request,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(student_only)
):
    # Get student enrolled classes and perkuliahan
    e_stmt = select(MahasiswaKelas).where(MahasiswaKelas.mahasiswa_id == current_user.id).options(selectinload(MahasiswaKelas.kelas))
    enrollments = (await db.execute(e_stmt)).scalars().all()
    kelas_ids = [e.kelas_id for e in enrollments]

    perkuliahan_list = []
    if kelas_ids:
        p_stmt = select(Perkuliahan).where(Perkuliahan.kelas_id.in_(kelas_ids)).options(
            selectinload(Perkuliahan.mata_kuliah),
            selectinload(Perkuliahan.kelas),
            selectinload(Perkuliahan.lecturer),
            selectinload(Perkuliahan.modules).selectinload(Module.chapters).selectinload(Chapter.subchapters)
        )
        perkuliahan_list = (await db.execute(p_stmt)).scalars().all()

    # Active in-class assignment check
    active_in_class_task = await get_student_active_in_class_task(db, current_user.id)

    # Active schedules due today or earlier (Spaced Repetition SM-2)
    due_schedules = await get_student_due_schedules(db, current_user.id)

    # All active schedules for student (to calculate actual SM-2 memory stability)
    all_schedules_stmt = select(Schedule).where(Schedule.student_id == current_user.id)
    all_schedules_raw = (await db.execute(all_schedules_stmt)).scalars().all()
    valid_all_schedules = await filter_and_cleanup_orphan_schedules(db, all_schedules_raw)

    # Clean up any orphaned test attempts whose materials have been deleted
    await cleanup_orphan_test_attempts(db, current_user.id)

    # Recent test attempts (all types)
    test_attempts_stmt = (
        select(TestAttempt)
        .where(TestAttempt.student_id == current_user.id)
        .order_by(TestAttempt.created_at.desc())
    )
    test_attempts_history = (await db.execute(test_attempts_stmt)).scalars().all()

    has_attempts = bool(test_attempts_history)
    has_schedules = bool(valid_all_schedules)

    # Calculate streak (active attempt days)
    if test_attempts_history:
        attempt_dates = {to_local_datetime(a.created_at).date() for a in test_attempts_history if a.created_at}
        streak_count = len(attempt_dates)
    else:
        streak_count = 0

    # Calculate memory retention metrics and chart dataset
    if test_attempts_history:
        avg_score = round(sum([a.score_percentage for a in test_attempts_history]) / len(test_attempts_history), 1)
        recent_attempts = list(reversed(test_attempts_history[:5]))
        chart_labels = [to_local_datetime(a.created_at).strftime("%d %b") for a in recent_attempts if a.created_at]
        chart_scores = [round(a.score_percentage, 1) for a in recent_attempts]
        ebbinghaus_scores = [100, 58, 35, 25, 18]

        high_count = sum(1 for a in test_attempts_history if a.score_percentage >= 85)
        mid_count = sum(1 for a in test_attempts_history if 70 <= a.score_percentage < 85)
        low_count = sum(1 for a in test_attempts_history if a.score_percentage < 70)
        total_count = len(test_attempts_history)

        student_mastery_stats = {
            "high": round((high_count / total_count) * 100),
            "mid": round((mid_count / total_count) * 100),
            "low": round((low_count / total_count) * 100),
        }
    else:
        avg_score = 0.0
        chart_labels = ["Sesi 1", "Sesi 2", "Sesi 3", "Sesi 4", "Sesi 5"]
        chart_scores = [0, 0, 0, 0, 0]
        ebbinghaus_scores = [0, 0, 0, 0, 0]
        student_mastery_stats = {"high": 0, "mid": 0, "low": 0}

    # Stabilitas memori berdasarkan rata-rata interval SM-2 jadwal aktif
    if valid_all_schedules:
        avg_interval = round(sum(s.interval for s in valid_all_schedules) / len(valid_all_schedules), 1)
        if avg_interval.is_integer():
            memory_stability_str = f"{int(avg_interval)} Hari"
        else:
            memory_stability_str = f"{avg_interval} Hari"
    else:
        memory_stability_str = "0 Hari"

    # Hitung retensi memori untuk masing-masing mata kuliah perkuliahan mahasiswa (hanya modul aktif)
    course_retentions = []
    for p in perkuliahan_list:
        active_p_mods = [m for m in p.modules if getattr(m, 'is_active', True)]
        p_mod_ids = {m.id for m in active_p_mods}
        p_chap_ids = {c.id for m in active_p_mods for c in m.chapters}
        p_sub_ids = {s.id for m in active_p_mods for c in m.chapters for s in c.subchapters}

        p_attempts = []
        seen_att_ids = set()
        for a in test_attempts_history:
            if a.id in seen_att_ids:
                continue
            is_match = False
            if p.mata_kuliah and a.course_name and a.course_name.strip().lower() == p.mata_kuliah.name.strip().lower():
                is_match = True
            elif a.segment_level in ["subchapter", "pretest"] and a.segment_ref_id in p_sub_ids:
                is_match = True
            elif a.segment_level == "chapter" and a.segment_ref_id in p_chap_ids:
                is_match = True
            elif a.segment_level == "module" and a.segment_ref_id in p_mod_ids:
                is_match = True

            if is_match:
                p_attempts.append(a)
                seen_att_ids.add(a.id)

        if p_attempts:
            p_retention = round(sum(a.score_percentage for a in p_attempts) / len(p_attempts), 1)
            p_has = True
        else:
            p_retention = 0.0
            p_has = False

        if not p_has:
            status_label = "Belum Ada Data Kuis"
            status_color = "#64748b"
            status_badge = "badge-secondary"
        elif p_retention >= 85:
            status_label = "Memori Sangat Terjaga (Tinggi)"
            status_color = "#10b981"
            status_badge = "badge-success"
        elif p_retention >= 70:
            status_label = "Memori Cukup Baik (Stabil)"
            status_color = "#4f46e5"
            status_badge = "badge-info"
        else:
            status_label = "Perlu Penguatan Memori"
            status_color = "#f59e0b"
            status_badge = "badge-warning"

        course_retentions.append({
            "id": p.id,
            "kode_mk": p.mata_kuliah.kode_mk if p.mata_kuliah else "-",
            "name": p.mata_kuliah.name if p.mata_kuliah else "Mata Kuliah",
            "sks": p.mata_kuliah.sks if p.mata_kuliah else 0,
            "kelas_name": p.kelas.name if p.kelas else "-",
            "lecturer_name": p.lecturer.full_name if p.lecturer else "-",
            "retention_score": p_retention,
            "has_attempts": p_has,
            "total_quizzes": len(p_attempts),
            "passed_count": sum(1 for a in p_attempts if a.is_passed),
            "total_modules": len(active_p_mods),
            "total_subchapters": len(p_sub_ids),
            "status_label": status_label,
            "status_color": status_color,
            "status_badge": status_badge,
            "url": f"/student/perkuliahan/{p.id}"
        })

    metrics = {
        "retention_score": avg_score,
        "total_attempts": len(test_attempts_history),
        "total_quizzes_taken": len(test_attempts_history),
        "due_reviews": len(due_schedules),
        "memory_stability": memory_stability_str
    }

    return templates.TemplateResponse("student/dashboard.html", {
        "request": request,
        "current_user": current_user,
        "active_menu": "dashboard",
        "perkuliahan_list": perkuliahan_list,
        "course_retentions": course_retentions,
        "due_schedules": due_schedules,
        "due_daily_review": bool(due_schedules),
        "active_in_class_task": active_in_class_task,
        "test_attempts_history": test_attempts_history,
        "has_attempts": has_attempts,
        "has_schedules": has_schedules,
        "streak_count": streak_count,
        "metrics": metrics,
        "chart_labels": chart_labels,
        "chart_scores": chart_scores,
        "ebbinghaus_scores": ebbinghaus_scores,
        "student_mastery_stats": student_mastery_stats
    })

# --- 2. MATERI READER (3-COLUMN LAYOUT) ---
@router.get("/materi/{subchapter_id}", response_class=HTMLResponse)
async def student_read_materi(
    subchapter_id: int,
    request: Request,
    current_user: User = Depends(student_only),
    db: AsyncSession = Depends(get_db)
):
    # Blokir akses jika terdapat tugas sesi kelas yang sedang aktif
    active_in_class_task = await get_student_active_in_class_task(db, current_user.id)
    if active_in_class_task:
        return RedirectResponse(url="/student/dashboard", status_code=303)

    # FR-35: Mahasiswa wajib menyelesaikan kuis pengulangan (Daily Review) yang jatuh tempo sebelum membaca materi baru
    due_schedules = await get_student_due_schedules(db, current_user.id)
    if due_schedules:
        return RedirectResponse(url="/student/dashboard", status_code=303)

    sub_stmt = select(Subchapter).where(Subchapter.id == subchapter_id).options(
        selectinload(Subchapter.chapter).selectinload(Chapter.module).selectinload(Module.perkuliahan).selectinload(Perkuliahan.mata_kuliah),
        selectinload(Subchapter.chapter).selectinload(Chapter.module).selectinload(Module.perkuliahan).selectinload(Perkuliahan.modules).selectinload(Module.chapters).selectinload(Chapter.subchapters)
    )
    sub = (await db.execute(sub_stmt)).scalar_one_or_none()
    if not sub:
        raise HTTPException(status_code=404, detail="Subbab tidak ditemukan.")

    # Verifikasi apakah modul dari subbab ini berstatus aktif
    if sub.chapter and sub.chapter.module and not getattr(sub.chapter.module, 'is_active', True) and current_user.role != "admin":
        raise HTTPException(status_code=404, detail="Modul pembelajaran ini sedang dinonaktifkan oleh dosen.")

    # Verifikasi Otorisasi Akses Kelas (Anti-IDOR)
    is_allowed = await verify_student_segment_access(db, current_user.id, "subchapter", subchapter_id)
    if not is_allowed and current_user.role != "admin":
        raise HTTPException(status_code=403, detail="Anda tidak terdaftar dalam kelas mata kuliah ini.")

    perkuliahan = sub.chapter.module.perkuliahan

    # Build complete sequential learning queue (Subchapters + Subchapter Exams + Chapter Exams + Module Exams)
    nav_items = []
    all_subs = []
    for mod in perkuliahan.modules:
        if not getattr(mod, 'is_active', True):
            continue  # Lewati modul yang dinonaktifkan oleh dosen
        for chap in mod.chapters:
            for s in chap.subchapters:
                all_subs.append(s)
                # 1. Subchapter Reading Node
                nav_items.append({
                    "key": f"subchapter_read_{s.id}",
                    "type": "subchapter",
                    "id": s.id,
                    "title": s.title,
                    "url": f"/student/materi/{s.id}"
                })
                # 2. Subchapter Exam Node
                nav_items.append({
                    "key": f"subchapter_exam_{s.id}",
                    "type": "quiz_subchapter",
                    "id": s.id,
                    "title": f"Ujian Subbab: {s.title}",
                    "url": f"/student/quiz/subchapter/{s.id}?mode=posttest"
                })
            # 3. Chapter Exam Node
            nav_items.append({
                "key": f"chapter_exam_{chap.id}",
                "type": "quiz_chapter",
                "id": chap.id,
                "title": f"Ujian Bab {chap.order_number}: {chap.title}",
                "url": f"/student/quiz/chapter/{chap.id}?mode=posttest"
            })
        # 4. Module Exam Node
        nav_items.append({
            "key": f"module_exam_{mod.id}",
            "type": "quiz_module",
            "id": mod.id,
            "title": f"Ujian Modul: {mod.title}",
            "url": f"/student/quiz/module/{mod.id}?mode=posttest"
        })

    current_key = f"subchapter_read_{subchapter_id}"
    current_nav_idx = -1
    for idx, item in enumerate(nav_items):
        if item["key"] == current_key:
            current_nav_idx = idx
            break

    prev_item = nav_items[current_nav_idx - 1] if current_nav_idx > 0 else None
    next_item = nav_items[current_nav_idx + 1] if (current_nav_idx >= 0 and current_nav_idx < len(nav_items) - 1) else None

    # Fetch student passed segments (score >= 70.0)
    passed_segments = set()
    try:
        p_stmt = select(Schedule).where(Schedule.student_id == current_user.id, Schedule.is_passed == True)
        passed_scheds = (await db.execute(p_stmt)).scalars().all()
        for ps in passed_scheds:
            passed_segments.add(f"{ps.segment_level}_{ps.segment_ref_id}")
    except Exception:
        pass

    # Fetch available exams with questions
    available_exams = set()
    try:
        mod_ids = [m.id for m in perkuliahan.modules]
        chap_ids = [c.id for m in perkuliahan.modules for c in (m.chapters or [])]
        sub_ids = [s.id for m in perkuliahan.modules for c in (m.chapters or []) for s in (c.subchapters or [])]
        q_conditions = []
        if mod_ids:
            q_conditions.append(Question.module_id.in_(mod_ids))
        if chap_ids:
            q_conditions.append(Question.chapter_id.in_(chap_ids))
        if sub_ids:
            q_conditions.append(Question.subchapter_id.in_(sub_ids))

        if q_conditions:
            q_stmt = select(Question).where(or_(*q_conditions))
            questions_list = (await db.execute(q_stmt)).scalars().all()
            for q in questions_list:
                if q.segment_level == "subchapter" and q.subchapter_id:
                    available_exams.add(f"subchapter_{q.subchapter_id}")
                elif q.segment_level == "chapter" and q.chapter_id:
                    available_exams.add(f"chapter_{q.chapter_id}")
                elif q.segment_level == "module" and q.module_id:
                    available_exams.add(f"module_{q.module_id}")
    except Exception:
        pass

    # Calculate sequential subchapter unlock status
    unlocked_sub_ids = set()
    if BYPASS_EXAM_PROGRESSION:
        # Mode Pengujian: Semua subbab otomatis terbuka tanpa terkunci
        unlocked_sub_ids = {s.id for s in all_subs}
    else:
        if all_subs:
            unlocked_sub_ids.add(all_subs[0].id)
            sub_to_chap = {}
            chap_to_subs = {}
            for mod in perkuliahan.modules:
                for chap in mod.chapters:
                    chap_subs = []
                    for s in chap.subchapters:
                        sub_to_chap[s.id] = chap
                        chap_subs.append(s)
                    chap_to_subs[chap.id] = chap_subs

            for i in range(1, len(all_subs)):
                prev_s = all_subs[i - 1]
                curr_s = all_subs[i]
                sub_k = f"subchapter_{prev_s.id}"
                prev_sub_cleared = (sub_k in passed_segments or sub_k not in available_exams)

                prev_c = sub_to_chap[prev_s.id]
                c_subs = chap_to_subs[prev_c.id]
                is_last_in_chap = (c_subs[-1].id == prev_s.id)
                chap_k = f"chapter_{prev_c.id}"
                chap_cleared = True
                if is_last_in_chap:
                    chap_cleared = (chap_k in passed_segments or chap_k not in available_exams)

                if prev_s.id in unlocked_sub_ids and prev_sub_cleared and chap_cleared:
                    unlocked_sub_ids.add(curr_s.id)

    # Protection: If student attempts to access a locked subchapter URL, redirect to last unlocked
    if not BYPASS_EXAM_PROGRESSION and sub.id not in unlocked_sub_ids:
        unlocked_list = [s.id for s in all_subs if s.id in unlocked_sub_ids]
        target_id = unlocked_list[-1] if unlocked_list else subchapter_id
        return RedirectResponse(url=f"/student/materi/{target_id}?locked=1", status_code=status.HTTP_303_SEE_OTHER)

    # Initial priming modal dinonaktifkan agar mahasiswa langsung masuk ke materi bacaan
    show_priming_modal = False

    return templates.TemplateResponse("student/materi.html", {
        "request": request,
        "current_user": current_user,
        "active_menu": "materi",
        "subchapter": sub,
        "chapter": sub.chapter,
        "module": sub.chapter.module,
        "perkuliahan": perkuliahan,
        "prev_item": prev_item,
        "next_item": next_item,
        "available_exams": available_exams,
        "passed_segments": passed_segments,
        "unlocked_sub_ids": unlocked_sub_ids,
        "is_locked_notice": (request.query_params.get("locked") == "1"),
        "show_priming_modal": show_priming_modal,
        "streak_count": 5
    })

# --- 3. RETRIEVAL PRACTICE QUIZ ENGINE ---
@router.get("/quiz/{segment_level}/{segment_ref_id}", response_class=HTMLResponse)
async def student_quiz_page(
    segment_level: str, # 'subchapter', 'chapter', 'module', 'pretest'
    segment_ref_id: int,
    request: Request,
    mode: str = "posttest", # 'pretest', 'posttest'
    current_user: User = Depends(student_only),
    db: AsyncSession = Depends(get_db)
):
    actual_level = "subchapter" if segment_level == "pretest" else segment_level

    # Blokir akses jika terdapat tugas sesi kelas yang sedang aktif
    active_in_class_task = await get_student_active_in_class_task(db, current_user.id)
    if active_in_class_task:
        return RedirectResponse(url="/student/dashboard", status_code=303)

    # Jika ada kuis pengulangan Spaced Repetition yang jatuh tempo, hanya perbolehkan mengerjakan kuis yang sedang jatuh tempo
    due_schedules = await get_student_due_schedules(db, current_user.id)
    if due_schedules:
        is_due_segment = any(
            s.segment_level == actual_level and s.segment_ref_id == segment_ref_id
            for s in due_schedules
        )
        if not is_due_segment:
            return RedirectResponse(url="/student/dashboard", status_code=303)

    # Verifikasi Otorisasi Akses Kelas (Anti-IDOR)
    is_allowed = await verify_student_segment_access(db, current_user.id, actual_level, segment_ref_id)
    if not is_allowed and current_user.role != "admin":
        raise HTTPException(status_code=403, detail="Anda tidak terdaftar dalam kelas mata kuliah ini.")

    # Verifikasi status aktif modul terkait
    is_mod_active = True
    if actual_level == "subchapter":
        sub_check = (await db.execute(select(Subchapter).where(Subchapter.id == segment_ref_id).options(
            selectinload(Subchapter.chapter).selectinload(Chapter.module)
        ))).scalar_one_or_none()
        if sub_check and sub_check.chapter and sub_check.chapter.module:
            is_mod_active = getattr(sub_check.chapter.module, 'is_active', True)
    elif actual_level == "chapter":
        chap_check = (await db.execute(select(Chapter).where(Chapter.id == segment_ref_id).options(
            selectinload(Chapter.module)
        ))).scalar_one_or_none()
        if chap_check and chap_check.module:
            is_mod_active = getattr(chap_check.module, 'is_active', True)
    else:
        mod_check = (await db.execute(select(Module).where(Module.id == segment_ref_id))).scalar_one_or_none()
        if mod_check:
            is_mod_active = getattr(mod_check, 'is_active', True)

    if not is_mod_active and current_user.role != "admin":
        raise HTTPException(status_code=404, detail="Modul pembelajaran untuk ujian ini sedang dinonaktifkan oleh dosen.")

    q_stmt = select(Question).where(
        Question.segment_level == actual_level,
        Question.is_validated == True
    )
    if actual_level == "subchapter":
        q_stmt = q_stmt.where(Question.subchapter_id == segment_ref_id)
    elif actual_level == "chapter":
        q_stmt = q_stmt.where(Question.chapter_id == segment_ref_id)
    else:
        q_stmt = q_stmt.where(Question.module_id == segment_ref_id)

    questions = (await db.execute(q_stmt)).scalars().all()

    # Ambil durasi batas waktu kuis (timer) dari segmen materi terkait
    duration_minutes = 15
    quiz_title = f"Kuis Evaluasi Retensi Memori (Level: {segment_level.upper()})"
    if actual_level == "subchapter":
        sub_item = (await db.execute(select(Subchapter).where(Subchapter.id == segment_ref_id))).scalar_one_or_none()
        if sub_item:
            quiz_title = f"Ujian Subbab: {sub_item.title}"
            duration_minutes = sub_item.quiz_duration_minutes or 15
    elif actual_level == "chapter":
        chap_item = (await db.execute(select(Chapter).where(Chapter.id == segment_ref_id))).scalar_one_or_none()
        if chap_item:
            quiz_title = f"Ujian Bab {chap_item.order_number}: {chap_item.title}"
            duration_minutes = chap_item.quiz_duration_minutes or 30
    else:
        mod_item = (await db.execute(select(Module).where(Module.id == segment_ref_id))).scalar_one_or_none()
        if mod_item:
            quiz_title = f"Ujian Akhir Modul: {mod_item.title}"
            duration_minutes = mod_item.quiz_duration_minutes or 60

    duration_minutes = max(5, min(120, duration_minutes))
    duration_seconds = duration_minutes * 60

    # Ambil riwayat attempt ujian mahasiswa untuk seed deterministik per attempt
    attempt_count_stmt = select(func.count(TestAttempt.id)).where(
        TestAttempt.student_id == current_user.id,
        TestAttempt.segment_level == segment_level,
        TestAttempt.segment_ref_id == segment_ref_id
    )
    attempt_count = (await db.execute(attempt_count_stmt)).scalar() or 0

    # Seed unik berbasis ID mahasiswa, level segmen, ref_id, dan riwayat attempt
    # Memastikan:
    # 1. Mahasiswa A dan Mahasiswa B mendapatkan urutan soal & urutan opsi yang berbeda (anti-concurrence/cheating)
    # 2. Jika mahasiswa me-refresh halaman saat ujian, urutan soal & opsi tetap konsisten (tidak teracak ulang di tengah ujian)
    # 3. Jika mahasiswa mengulang ujian (attempt baru), diberikan urutan acakan baru
    seed_base = f"quiz_{current_user.id}_{actual_level}_{segment_ref_id}_att_{attempt_count}"
    rng = random.Random(seed_base)

    # Pisahkan soal PG dan non-PG (esai)
    pg_questions = [q for q in questions if q.question_type == "pg"]
    other_questions = [q for q in questions if q.question_type != "pg"]

    # Acak urutan butir soal pilihan ganda untuk masing-masing mahasiswa
    rng.shuffle(pg_questions)

    # Gabungkan kembali soal (soal PG teracak di awal, disusul esai jika ada)
    ordered_questions = pg_questions + other_questions

    # Parse dan acak opsi pilihan ganda untuk masing-masing butir soal
    parsed_questions = []
    for q in ordered_questions:
        if q.question_type == "pg":
            raw_opts = []
            if q.options:
                try:
                    raw_opts = json.loads(q.options)
                except Exception:
                    raw_opts = [q.options]

            # Ekstrak huruf kunci asli (A, B, C, D...) dan teks murni opsi
            option_items = []
            for idx, raw_opt in enumerate(raw_opts):
                fallback_letter = chr(65 + idx) if idx < 26 else str(idx + 1)
                opt_str = str(raw_opt).strip()
                match = re.match(r"^([A-Za-z])[\.\:\)\-]\s*(.*)$", opt_str, re.DOTALL)
                if match:
                    orig_letter = match.group(1).upper()
                    core_text = match.group(2).strip()
                else:
                    orig_letter = fallback_letter
                    core_text = opt_str

                option_items.append({
                    "orig_letter": orig_letter,
                    "core_text": core_text
                })

            # Acak urutan opsi menggunakan seed deterministik per butir soal
            opt_rng = random.Random(f"{seed_base}_q_{q.id}")
            opt_rng.shuffle(option_items)

            # Format ulang opsi dengan penomoran rapi A, B, C, D...
            # Nilai 'value' tetap merujuk ke orig_letter agar penilaian backend 100% akurat
            formatted_opts = []
            for idx, item in enumerate(option_items):
                disp_letter = chr(65 + idx) if idx < 26 else str(idx + 1)
                disp_text = f"{disp_letter}. {item['core_text']}" if item["core_text"] else disp_letter
                formatted_opts.append({
                    "value": item["orig_letter"],
                    "text": disp_text,
                    "disp_letter": disp_letter
                })

            parsed_questions.append({
                "id": q.id,
                "question_type": q.question_type,
                "question_text": q.question_text,
                "options": formatted_opts
            })
        else:
            parsed_questions.append({
                "id": q.id,
                "question_type": q.question_type,
                "question_text": q.question_text,
                "options": []
            })

    return templates.TemplateResponse("student/quiz.html", {
        "request": request,
        "current_user": current_user,
        "active_menu": "materi",
        "segment_level": segment_level,
        "segment_ref_id": segment_ref_id,
        "quiz_title": quiz_title,
        "duration_minutes": duration_minutes,
        "duration_seconds": duration_seconds,
        "questions": parsed_questions,
        "mode": mode
    })

@router.get("/quiz/{segment_level}/{segment_ref_id}/meta")
async def get_quiz_metadata(
    segment_level: str,
    segment_ref_id: int,
    current_user: User = Depends(student_only),
    db: AsyncSession = Depends(get_db)
):
    actual_level = "subchapter" if segment_level == "pretest" else segment_level
    duration_minutes = 15
    quiz_title = f"Ujian {segment_level.capitalize()}"

    # Verifikasi status modul
    is_mod_active = True
    if actual_level == "subchapter":
        sub_item = (await db.execute(select(Subchapter).where(Subchapter.id == segment_ref_id).options(
            selectinload(Subchapter.chapter).selectinload(Chapter.module)
        ))).scalar_one_or_none()
        if sub_item and sub_item.chapter and sub_item.chapter.module:
            is_mod_active = getattr(sub_item.chapter.module, 'is_active', True)
    elif actual_level == "chapter":
        chap_item = (await db.execute(select(Chapter).where(Chapter.id == segment_ref_id).options(
            selectinload(Chapter.module)
        ))).scalar_one_or_none()
        if chap_item and chap_item.module:
            is_mod_active = getattr(chap_item.module, 'is_active', True)
    else:
        mod_item = (await db.execute(select(Module).where(Module.id == segment_ref_id))).scalar_one_or_none()
        if mod_item:
            is_mod_active = getattr(mod_item, 'is_active', True)

    if not is_mod_active and current_user.role != "admin":
        raise HTTPException(status_code=404, detail="Modul pembelajaran untuk ujian ini sedang dinonaktifkan oleh dosen.")
    
    if actual_level == "subchapter":
        sub_item = (await db.execute(select(Subchapter).where(Subchapter.id == segment_ref_id))).scalar_one_or_none()
        if sub_item:
            quiz_title = f"Ujian Subbab: {sub_item.title}"
            duration_minutes = sub_item.quiz_duration_minutes or 15
    elif actual_level == "chapter":
        chap_item = (await db.execute(select(Chapter).where(Chapter.id == segment_ref_id))).scalar_one_or_none()
        if chap_item:
            quiz_title = f"Ujian Bab {chap_item.order_number}: {chap_item.title}"
            duration_minutes = chap_item.quiz_duration_minutes or 30
    else:
        mod_item = (await db.execute(select(Module).where(Module.id == segment_ref_id))).scalar_one_or_none()
        if mod_item:
            quiz_title = f"Ujian Akhir Modul: {mod_item.title}"
            duration_minutes = mod_item.quiz_duration_minutes or 60

    duration_minutes = max(5, min(120, duration_minutes))
    return {
        "title": quiz_title,
        "segment_level": actual_level,
        "segment_ref_id": segment_ref_id,
        "duration_minutes": duration_minutes,
        "duration_seconds": duration_minutes * 60
    }

@router.get("/quiz/submit")
async def student_quiz_submit_get():
    return RedirectResponse(url="/student/dashboard", status_code=303)

@router.post("/quiz/submit")
async def student_quiz_submit(
    request: Request,
    current_user: User = Depends(student_only),
    db: AsyncSession = Depends(get_db)
):
    form_data = await request.form()
    segment_level = form_data.get("segment_level", "subchapter")
    segment_ref_id = int(form_data.get("segment_ref_id", 0))

    # Verifikasi Otorisasi Akses Kelas (Anti-IDOR)
    actual_level = "subchapter" if segment_level == "pretest" else segment_level
    is_allowed = await verify_student_segment_access(db, current_user.id, actual_level, segment_ref_id)
    if not is_allowed and current_user.role != "admin":
        raise HTTPException(status_code=403, detail="Anda tidak terdaftar dalam kelas mata kuliah ini.")

    q_stmt = select(Question).where(
        Question.segment_level == ( "subchapter" if segment_level == "pretest" else segment_level ),
        Question.is_validated == True
    )
    if segment_level in ["subchapter", "pretest"]:
        q_stmt = q_stmt.where(Question.subchapter_id == segment_ref_id)
    elif segment_level == "chapter":
        q_stmt = q_stmt.where(Question.chapter_id == segment_ref_id)
    else:
        q_stmt = q_stmt.where(Question.module_id == segment_ref_id)

    questions = (await db.execute(q_stmt)).scalars().all()

    # Determine exam title and course name
    exam_title = "Ujian"
    course_name = "Mata Kuliah"
    if segment_level in ["subchapter", "pretest"]:
        sub_stmt = select(Subchapter).options(selectinload(Subchapter.chapter).selectinload(Chapter.module).selectinload(Module.perkuliahan).selectinload(Perkuliahan.mata_kuliah)).where(Subchapter.id == segment_ref_id)
        sub_obj = (await db.execute(sub_stmt)).scalar_one_or_none()
        if sub_obj:
            exam_title = f"Ujian Subbab: {sub_obj.title}"
            course_name = sub_obj.chapter.module.perkuliahan.mata_kuliah.name
    elif segment_level == "chapter":
        chap_stmt = select(Chapter).options(selectinload(Chapter.module).selectinload(Module.perkuliahan).selectinload(Perkuliahan.mata_kuliah)).where(Chapter.id == segment_ref_id)
        chap_obj = (await db.execute(chap_stmt)).scalar_one_or_none()
        if chap_obj:
            exam_title = f"Ujian Bab {chap_obj.order_number}: {chap_obj.title}"
            course_name = chap_obj.module.perkuliahan.mata_kuliah.name
    elif segment_level == "module":
        mod_stmt = select(Module).options(selectinload(Module.perkuliahan).selectinload(Perkuliahan.mata_kuliah)).where(Module.id == segment_ref_id)
        mod_obj = (await db.execute(mod_stmt)).scalar_one_or_none()
        if mod_obj:
            exam_title = f"Ujian Akhir Modul: {mod_obj.title}"
            course_name = mod_obj.perkuliahan.mata_kuliah.name

    correct_count = 0
    total_earned_score = 0.0
    total_questions = len(questions)
    results_detail = []

    for q in questions:
        student_ans = form_data.get(f"q_{q.id}", "").strip()
        sim_score = None
        is_corr = False
        score_100 = 0.0

        if q.question_type == "pg":
            norm_student = student_ans.upper().strip()
            norm_correct = (q.correct_option or "").upper().strip()
            if norm_student and (norm_student == norm_correct or norm_correct.startswith(norm_student)):
                is_corr = True
                score_100 = 100.0
                total_earned_score += 1.0
                correct_count += 1
            else:
                score_100 = 0.0
        else:
            sim_score, is_corr = grade_essay_answer(
                student_answer=student_ans,
                answer_key=q.answer_key or "",
                answer_embedding_json=q.answer_embedding
            )
            score_100 = round((sim_score or 0.0) * 100.0, 1)
            total_earned_score += (sim_score or 0.0)
            if (sim_score or 0.0) >= 0.5:
                correct_count += 1

        # Record attempt in QuizAttempt
        attempt = QuizAttempt(
            student_id=current_user.id,
            question_id=q.id,
            student_answer=student_ans,
            similarity_score=sim_score,
            is_correct=is_corr
        )
        db.add(attempt)

        opts_list = []
        if q.options:
            try:
                opts_list = json.loads(q.options)
            except Exception:
                opts_list = [q.options]

        results_detail.append({
            "question_id": q.id,
            "question_type": q.question_type,
            "question_text": q.question_text,
            "options": opts_list,
            "correct_option": q.correct_option,
            "answer_key": q.answer_key,
            "student_answer": student_ans,
            "is_correct": is_corr,
            "similarity_score": sim_score,
            "score_100": score_100
        })

    await db.commit()

    score_percentage = (total_earned_score / total_questions * 100.0) if total_questions > 0 else 100.0
    is_passed = (score_percentage >= 70.0)
    quality = convert_percentage_to_quality(score_percentage)

    # Record overall TestAttempt entry
    test_attempt_obj = TestAttempt(
        student_id=current_user.id,
        segment_level=segment_level,
        segment_ref_id=segment_ref_id,
        title=exam_title,
        course_name=course_name,
        score_percentage=round(score_percentage, 1),
        is_passed=is_passed,
        correct_count=correct_count,
        total_questions=total_questions,
        details_json=json.dumps(results_detail, ensure_ascii=False)
    )
    db.add(test_attempt_obj)

    # Recalculate SM-2 Schedule
    sched_stmt = select(Schedule).where(
        Schedule.student_id == current_user.id,
        Schedule.segment_level == segment_level,
        Schedule.segment_ref_id == segment_ref_id
    )
    sched = (await db.execute(sched_stmt)).scalar_one_or_none()

    old_reps = sched.repetition_count if sched else 0
    old_ef = sched.easiness_factor if sched else 2.5
    old_interval = sched.interval if sched else 1

    new_reps, new_ef, new_interval, next_rev = calculate_sm2_schedule(
        quality=quality,
        repetitions=old_reps,
        easiness_factor=old_ef,
        interval=old_interval
    )

    if sched:
        sched.repetition_count = new_reps
        sched.easiness_factor = new_ef
        sched.interval = new_interval
        sched.next_review = next_rev
        if is_passed:
            sched.is_passed = True
    else:
        new_sched = Schedule(
            student_id=current_user.id,
            segment_level=segment_level,
            segment_ref_id=segment_ref_id,
            repetition_count=new_reps,
            easiness_factor=new_ef,
            interval=new_interval,
            next_review=next_rev,
            is_passed=is_passed
        )
        db.add(new_sched)
    
    await db.commit()

    # Tentukan URL materi berikutnya jika tersedia
    next_material_url = None
    if segment_level in ["subchapter", "pretest"]:
        sub_stmt = select(Subchapter).options(
            selectinload(Subchapter.chapter).selectinload(Chapter.module).selectinload(Module.perkuliahan).selectinload(Perkuliahan.modules).selectinload(Module.chapters).selectinload(Chapter.subchapters)
        ).where(Subchapter.id == segment_ref_id)
        current_sub = (await db.execute(sub_stmt)).scalar_one_or_none()
        if current_sub and current_sub.chapter and current_sub.chapter.module and current_sub.chapter.module.perkuliahan:
            all_perk_subs = []
            for m in current_sub.chapter.module.perkuliahan.modules:
                for c in m.chapters:
                    for s in c.subchapters:
                        all_perk_subs.append(s)
            
            for idx, s in enumerate(all_perk_subs):
                if s.id == segment_ref_id:
                    if idx + 1 < len(all_perk_subs):
                        next_material_url = f"/student/materi/{all_perk_subs[idx + 1].id}"
                    elif current_sub.chapter and current_sub.chapter.module:
                        next_material_url = f"/student/quiz/module/{current_sub.chapter.module.id}?mode=posttest"
                    break

    return templates.TemplateResponse("student/quiz_result.html", {
        "request": request,
        "current_user": current_user,
        "active_menu": "materi",
        "score_percentage": round(score_percentage, 1),
        "is_passed": is_passed,
        "correct_count": correct_count,
        "total_questions": total_questions,
        "quality": quality,
        "next_review": next_rev.strftime("%Y-%m-%d"),
        "results_detail": results_detail,
        "segment_level": segment_level,
        "segment_ref_id": segment_ref_id,
        "attempt_id": test_attempt_obj.id,
        "bypass_progression": BYPASS_EXAM_PROGRESSION,
        "next_material_url": next_material_url
    })

# --- 4. DETAIL HISTORY PENGERJAAN UJIAN ---
@router.get("/history/{attempt_id}", response_class=HTMLResponse)
async def student_history_detail(
    attempt_id: int,
    request: Request,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    stmt = select(TestAttempt).where(TestAttempt.id == attempt_id)
    test_attempt = (await db.execute(stmt)).scalar_one_or_none()
    if not test_attempt:
        raise HTTPException(status_code=404, detail="Riwayat pengerjaan ujian tidak ditemukan.")

    if current_user.role == "mahasiswa" and test_attempt.student_id != current_user.id:
        raise HTTPException(status_code=403, detail="Anda tidak memiliki akses ke riwayat pengerjaan ujian ini.")

    results_detail = []
    if test_attempt.details_json:
        try:
            results_detail = json.loads(test_attempt.details_json)
        except Exception:
            results_detail = []

    # Ambil catatan elaborasi metakognitif (refleksi mandiri) mahasiswa untuk segmen ujian ini
    ref_stmt = select(Reflection).where(
        Reflection.student_id == test_attempt.student_id,
        Reflection.segment_level == test_attempt.segment_level,
        Reflection.segment_ref_id == test_attempt.segment_ref_id,
        Reflection.is_initial_priming == False
    ).order_by(Reflection.created_at.desc())
    reflection = (await db.execute(ref_stmt)).scalars().first()

    return templates.TemplateResponse("student/history_detail.html", {
        "request": request,
        "current_user": current_user,
        "active_menu": "dashboard",
        "attempt": test_attempt,
        "results_detail": results_detail,
        "reflection": reflection
    })

# --- 4. REFLEKSI MANDIRI / ELABORASI METAKOGNITIF ---
@router.get("/reflection")
async def student_reflection_get():
    return RedirectResponse(url="/student/dashboard", status_code=303)

@router.post("/reflection")
async def submit_reflection(
    segment_level: str = Form(...),
    segment_ref_id: int = Form(...),
    content: str = Form(...),
    redirect_to: Optional[str] = Form(None),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(student_only)
):
    clean_content = content.strip()
    # BVA M04 Check: Panjang teks refleksi mandiri (PR: 1 s.d. 1000 karakter)
    if not (1 <= len(clean_content) <= 1000):
        err_msg = urllib.parse.quote("Panjang teks refleksi mandiri harus antara 1 sampai 1000 karakter.")
        redirect_url = redirect_to if (redirect_to and redirect_to.startswith("/")) else "/student/dashboard"
        sep = "&" if "?" in redirect_url else "?"
        return RedirectResponse(url=f"{redirect_url}{sep}error={err_msg}", status_code=303)

    # Periksa apakah sudah ada catatan elaborasi post-test untuk segmen ini
    ref_stmt = select(Reflection).where(
        Reflection.student_id == current_user.id,
        Reflection.segment_level == segment_level,
        Reflection.segment_ref_id == segment_ref_id,
        Reflection.is_initial_priming == False
    ).order_by(Reflection.created_at.desc())
    existing_ref = (await db.execute(ref_stmt)).scalars().first()
    if existing_ref:
        existing_ref.content = clean_content
        existing_ref.created_at = datetime.utcnow()
    else:
        ref = Reflection(
            student_id=current_user.id,
            segment_level=segment_level,
            segment_ref_id=segment_ref_id,
            content=clean_content,
            is_initial_priming=False
        )
        db.add(ref)
    await db.commit()

    if redirect_to and redirect_to.startswith("/"):
        return RedirectResponse(url=redirect_to, status_code=303)
    return RedirectResponse(url="/student/dashboard", status_code=303)

@router.post("/reflection/submit-priming")
async def submit_initial_priming(
    segment_level: str = Form("subchapter"),
    segment_ref_id: int = Form(...),
    content: str = Form(...),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(student_only)
):
    active_in_class_task = await get_student_active_in_class_task(db, current_user.id)
    if active_in_class_task:
        return RedirectResponse(url="/student/dashboard", status_code=303)

    due_schedules = await get_student_due_schedules(db, current_user.id)
    if due_schedules:
        return RedirectResponse(url="/student/dashboard", status_code=303)

    clean_content = content.strip()
    # BVA M04 Check: Panjang teks refleksi priming (PR: 1 s.d. 1000 karakter)
    if not (1 <= len(clean_content) <= 1000):
        err_msg = urllib.parse.quote("Panjang teks priming refleksi harus antara 1 sampai 1000 karakter.")
        return RedirectResponse(url=f"/student/materi/{segment_ref_id}?error={err_msg}", status_code=303)

    ref = Reflection(
        student_id=current_user.id,
        segment_level=segment_level,
        segment_ref_id=segment_ref_id,
        content=clean_content,
        is_initial_priming=True
    )
    db.add(ref)
    await db.commit()
    return RedirectResponse(url=f"/student/materi/{segment_ref_id}", status_code=303)

# --- 5. KELAS MAHASISWA (TAB MATA KULIAH & TAB KELAS) ---
@router.get("/kelas", response_class=HTMLResponse)
async def student_kelas_page(
    request: Request,
    tab: str = "matakuliah",
    current_user: User = Depends(student_only),
    db: AsyncSession = Depends(get_db)
):
    active_in_class_task = await get_student_active_in_class_task(db, current_user.id)
    if active_in_class_task:
        return RedirectResponse(url="/student/dashboard", status_code=303)

    due_schedules = await get_student_due_schedules(db, current_user.id)
    if due_schedules:
        return RedirectResponse(url="/student/dashboard", status_code=303)

    # Enrolled classes
    e_stmt = select(MahasiswaKelas).where(MahasiswaKelas.mahasiswa_id == current_user.id).options(
        selectinload(MahasiswaKelas.kelas).selectinload(Kelas.mahasiswa_members).selectinload(MahasiswaKelas.mahasiswa)
    )
    enrollments = (await db.execute(e_stmt)).scalars().all()
    kelas_ids = [e.kelas_id for e in enrollments]

    perkuliahan_list = []
    if kelas_ids:
        p_stmt = select(Perkuliahan).where(Perkuliahan.kelas_id.in_(kelas_ids)).options(
            selectinload(Perkuliahan.mata_kuliah),
            selectinload(Perkuliahan.lecturer),
            selectinload(Perkuliahan.kelas),
            selectinload(Perkuliahan.modules).selectinload(Module.chapters).selectinload(Chapter.subchapters)
        )
        perkuliahan_list = (await db.execute(p_stmt)).scalars().all()

    return templates.TemplateResponse("student/kelas.html", {
        "request": request,
        "current_user": current_user,
        "active_menu": "kelas",
        "active_tab": tab if tab in ["kelas", "matakuliah"] else "matakuliah",
        "enrollments": enrollments,
        "perkuliahan_list": perkuliahan_list
    })

# --- 5B. DETAIL MATA KULIAH & DAFTAR MODUL MAHASISWA ---
@router.get("/perkuliahan/{perkuliahan_id}", response_class=HTMLResponse)
@router.get("/matakuliah/{perkuliahan_id}", response_class=HTMLResponse)
async def student_matakuliah_detail_page(
    perkuliahan_id: int,
    request: Request,
    current_user: User = Depends(student_only),
    db: AsyncSession = Depends(get_db)
):
    active_in_class_task = await get_student_active_in_class_task(db, current_user.id)
    if active_in_class_task:
        return RedirectResponse(url="/student/dashboard", status_code=303)

    due_schedules = await get_student_due_schedules(db, current_user.id)
    if due_schedules:
        return RedirectResponse(url="/student/dashboard", status_code=303)

    # Verify enrollment
    e_stmt = select(MahasiswaKelas).where(MahasiswaKelas.mahasiswa_id == current_user.id)
    enrollments = (await db.execute(e_stmt)).scalars().all()
    student_kelas_ids = [e.kelas_id for e in enrollments]

    p_stmt = select(Perkuliahan).where(Perkuliahan.id == perkuliahan_id).options(
        selectinload(Perkuliahan.mata_kuliah),
        selectinload(Perkuliahan.lecturer),
        selectinload(Perkuliahan.kelas),
        selectinload(Perkuliahan.modules).selectinload(Module.chapters).selectinload(Chapter.subchapters)
    )
    perkuliahan = (await db.execute(p_stmt)).scalar_one_or_none()
    if not perkuliahan:
        raise HTTPException(status_code=404, detail="Mata kuliah perkuliahan tidak ditemukan.")

    if perkuliahan.kelas_id not in student_kelas_ids:
        raise HTTPException(status_code=403, detail="Anda tidak terdaftar dalam kelas mata kuliah ini.")

    # Hitung nilai retensi memori spesifik untuk mata kuliah ini (hanya modul aktif)
    active_modules = [m for m in perkuliahan.modules if getattr(m, 'is_active', True)]
    p_mod_ids = {m.id for m in active_modules}
    p_chap_ids = {c.id for m in active_modules for c in m.chapters}
    p_sub_ids = {s.id for m in active_modules for c in m.chapters for s in c.subchapters}

    c_attempts_stmt = (
        select(TestAttempt)
        .where(TestAttempt.student_id == current_user.id)
        .order_by(TestAttempt.created_at.desc())
    )
    all_student_attempts = (await db.execute(c_attempts_stmt)).scalars().all()

    c_attempts = []
    seen_ids = set()
    for a in all_student_attempts:
        if a.id in seen_ids:
            continue
        matches = False
        if perkuliahan.mata_kuliah and a.course_name and a.course_name.strip().lower() == perkuliahan.mata_kuliah.name.strip().lower():
            matches = True
        elif a.segment_level in ["subchapter", "pretest"] and a.segment_ref_id in p_sub_ids:
            matches = True
        elif a.segment_level == "chapter" and a.segment_ref_id in p_chap_ids:
            matches = True
        elif a.segment_level == "module" and a.segment_ref_id in p_mod_ids:
            matches = True

        if matches:
            c_attempts.append(a)
            seen_ids.add(a.id)

    if c_attempts:
        c_avg = round(sum(a.score_percentage for a in c_attempts) / len(c_attempts), 1)
        c_has = True
    else:
        c_avg = 0.0
        c_has = False

    if not c_has:
        status_label = "Belum Ada Data"
        status_color = "#64748b"
        status_badge = "badge-secondary"
    elif c_avg >= 85:
        status_label = "Sangat Terjaga"
        status_color = "#10b981"
        status_badge = "badge-success"
    elif c_avg >= 70:
        status_label = "Cukup Baik"
        status_color = "#4f46e5"
        status_badge = "badge-info"
    else:
        status_label = "Perlu Penguatan"
        status_color = "#f59e0b"
        status_badge = "badge-warning"

    course_retention = {
        "score": c_avg,
        "has_attempts": c_has,
        "total_quizzes": len(c_attempts),
        "passed_count": sum(1 for a in c_attempts if a.is_passed),
        "status_label": status_label,
        "status_color": status_color,
        "status_badge": status_badge
    }

    return templates.TemplateResponse("student/matakuliah_detail.html", {
        "request": request,
        "current_user": current_user,
        "active_menu": "kelas",
        "perkuliahan": perkuliahan,
        "course_retention": course_retention
    })

# --- 5C. REALTIME STATUS SYNC MODUL MAHASISWA ---
@router.get("/perkuliahan/{perkuliahan_id}/modules-status")
@router.get("/matakuliah/{perkuliahan_id}/modules-status")
async def student_modules_status(
    perkuliahan_id: int,
    current_user: User = Depends(student_only),
    db: AsyncSession = Depends(get_db)
):
    e_stmt = select(MahasiswaKelas).where(MahasiswaKelas.mahasiswa_id == current_user.id)
    enrollments = (await db.execute(e_stmt)).scalars().all()
    student_kelas_ids = [e.kelas_id for e in enrollments]

    p_stmt = select(Perkuliahan).where(Perkuliahan.id == perkuliahan_id).options(
        selectinload(Perkuliahan.modules).selectinload(Module.chapters).selectinload(Chapter.subchapters)
    )
    perkuliahan = (await db.execute(p_stmt)).scalar_one_or_none()
    if not perkuliahan or perkuliahan.kelas_id not in student_kelas_ids:
        return JSONResponse({"status": "error", "message": "Akses ditolak atau perkuliahan tidak ditemukan."}, status_code=403)

    active_modules_data = []
    total_subs = 0
    
    sorted_modules = sorted(perkuliahan.modules, key=lambda m: m.id)
    for mod in sorted_modules:
        if getattr(mod, 'is_active', True):
            mod_subs = 0
            first_sub_id = None
            chapters_list = []
            for c in sorted(mod.chapters, key=lambda ch: ch.order_number):
                mod_subs += len(c.subchapters)
                chapters_list.append({
                    "id": c.id,
                    "order_number": c.order_number,
                    "title": c.title
                })
                for s in sorted(c.subchapters, key=lambda sc: sc.order_number):
                    if not first_sub_id:
                        first_sub_id = s.id
            total_subs += mod_subs
            active_modules_data.append({
                "id": mod.id,
                "title": mod.title,
                "created_at_formatted": format_datetime(mod.created_at) if getattr(mod, 'created_at', None) else None,
                "chapters_count": len(mod.chapters),
                "subchapters_count": mod_subs,
                "first_sub_id": first_sub_id,
                "chapters": chapters_list
            })

    return JSONResponse({
        "status": "success",
        "perkuliahan_id": perkuliahan_id,
        "total_active_modules": len(active_modules_data),
        "total_active_subchapters": total_subs,
        "active_modules": active_modules_data
    })

@router.get("/materi/{subchapter_id}/check-status")
async def student_check_materi_status(
    subchapter_id: int,
    current_user: User = Depends(student_only),
    db: AsyncSession = Depends(get_db)
):
    sub = (await db.execute(
        select(Subchapter)
        .where(Subchapter.id == subchapter_id)
        .options(
            selectinload(Subchapter.chapter).selectinload(Chapter.module)
        )
    )).scalar_one_or_none()
    if not sub or not sub.chapter or not sub.chapter.module:
        return JSONResponse({"status": "not_found", "is_active": False}, status_code=404)
    
    mod = sub.chapter.module
    is_active = bool(getattr(mod, 'is_active', True))
    
    return JSONResponse({
        "status": "success",
        "subchapter_id": subchapter_id,
        "module_id": mod.id,
        "is_active": is_active,
        "perkuliahan_id": mod.perkuliahan_id
    })

# --- 6. TUGAS MAHASISWA ---
@router.get("/tugas", response_class=HTMLResponse)
async def student_tugas_list(
    request: Request,
    tab: str = "saat_ini",
    current_user: User = Depends(student_only),
    db: AsyncSession = Depends(get_db)
):
    active_in_class_task = await get_student_active_in_class_task(db, current_user.id)
    if active_in_class_task:
        return RedirectResponse(url="/student/dashboard", status_code=303)

    due_schedules = await get_student_due_schedules(db, current_user.id)
    if due_schedules:
        return RedirectResponse(url="/student/dashboard", status_code=303)

    e_stmt = select(MahasiswaKelas).where(MahasiswaKelas.mahasiswa_id == current_user.id)
    enrollments = (await db.execute(e_stmt)).scalars().all()
    kelas_ids = [e.kelas_id for e in enrollments]

    tugas_list = []
    if kelas_ids:
        t_stmt = select(Tugas).join(Perkuliahan).where(Perkuliahan.kelas_id.in_(kelas_ids)).options(
            selectinload(Tugas.perkuliahan).selectinload(Perkuliahan.mata_kuliah),
            selectinload(Tugas.perkuliahan).selectinload(Perkuliahan.modules).selectinload(Module.chapters).selectinload(Chapter.subchapters),
            selectinload(Tugas.pengumpulan_list)
        )
        tugas_list = (await db.execute(t_stmt)).scalars().all()

    now = datetime.utcnow()
    active_tugas = []
    history_tugas = []

    for t in tugas_list:
        sub_list = [s for s in t.pengumpulan_list if s.mahasiswa_id == current_user.id]
        has_submitted = bool(sub_list)
        submission = sub_list[0] if has_submitted else None
        
        # Calculate target materi URL for assigned learning material
        first_sub_id = None
        if t.segment_ref_id and (t.segment_level == 'subchapter' or not t.segment_level):
            first_sub_id = t.segment_ref_id
        elif t.perkuliahan and t.perkuliahan.modules:
            for m in t.perkuliahan.modules:
                for c in m.chapters:
                    if c.subchapters:
                        first_sub_id = c.subchapters[0].id
                        break
                if first_sub_id:
                    break
        t.target_materi_url = f"/student/materi/{first_sub_id}" if first_sub_id else f"/student/kelas/{t.perkuliahan_id}"

        if not has_submitted and t.deadline >= now:
            active_tugas.append((t, submission))
        else:
            history_tugas.append((t, submission))

    return templates.TemplateResponse("student/tugas.html", {
        "request": request,
        "current_user": current_user,
        "active_menu": "tugas",
        "active_tab": tab if tab in ["saat_ini", "riwayat"] else "saat_ini",
        "active_tugas": active_tugas,
        "history_tugas": history_tugas
    })

@router.get("/tugas/complete/{tugas_id}")
async def complete_tugas_materi(
    tugas_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(student_only)
):
    due_schedules = await get_student_due_schedules(db, current_user.id)
    if due_schedules:
        return RedirectResponse(url="/student/dashboard", status_code=303)

    stmt = select(Tugas).where(Tugas.id == tugas_id).options(
        selectinload(Tugas.perkuliahan).selectinload(Perkuliahan.modules).selectinload(Module.chapters).selectinload(Chapter.subchapters)
    )
    t = (await db.execute(stmt)).scalar_one_or_none()
    if not t:
        raise HTTPException(status_code=404, detail="Tugas tidak ditemukan.")

    existing_stmt = select(PengumpulanTugas).where(
        PengumpulanTugas.tugas_id == tugas_id,
        PengumpulanTugas.mahasiswa_id == current_user.id
    )
    sub = (await db.execute(existing_stmt)).scalar_one_or_none()
    if not sub:
        new_sub = PengumpulanTugas(
            tugas_id=tugas_id,
            mahasiswa_id=current_user.id,
            file_path="Materi Diselesaikan",
            nilai=100.0,
            waktu_kumpul=datetime.utcnow()
        )
        db.add(new_sub)
        await db.commit()

    first_sub_id = None
    if t.segment_ref_id and (t.segment_level == 'subchapter' or not t.segment_level):
        first_sub_id = t.segment_ref_id
    elif t.perkuliahan and t.perkuliahan.modules:
        for m in t.perkuliahan.modules:
            for c in m.chapters:
                if c.subchapters:
                    first_sub_id = c.subchapters[0].id
                    break
            if first_sub_id:
                break

    target_url = f"/student/materi/{first_sub_id}" if first_sub_id else f"/student/kelas/{t.perkuliahan_id}"
    return RedirectResponse(url=target_url, status_code=302)

@router.post("/tugas/{tugas_id}/upload")
async def upload_tugas_file(
    tugas_id: int,
    file: UploadFile = File(...),
    from_modal: Optional[str] = Form(None),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(student_only)
):
    # Verifikasi tugas
    stmt = select(Tugas).where(Tugas.id == tugas_id)
    t = (await db.execute(stmt)).scalar_one_or_none()
    if not t:
        raise HTTPException(status_code=404, detail="Tugas tidak ditemukan.")

    if not file or not file.filename:
        msg = urllib.parse.quote("Berkas tidak valid.")
        target = f"/student/dashboard?error={msg}" if from_modal else f"/student/tugas?error={msg}"
        return RedirectResponse(url=target, status_code=302)

    raw_name = os.path.basename(file.filename)
    ext = os.path.splitext(raw_name)[1].lower()
    # BVA M05 Check: Ekstensi Berkas (EB: .pdf/.docx valid, .exe/.zip fail)
    if ext not in [".pdf", ".docx"]:
        msg = urllib.parse.quote("Format berkas tidak didukung. Hanya berkas .pdf dan .docx yang diizinkan.")
        target = f"/student/dashboard?error={msg}" if from_modal else f"/student/tugas?error={msg}"
        return RedirectResponse(url=target, status_code=302)

    content = await file.read()
    # BVA M05 Check: File Size (FS: 0 byte fail, 1 s.d. 10 MB valid, > 10 MB fail)
    if len(content) == 0:
        msg = urllib.parse.quote("Berkas tugas kosong (0 byte).")
        target = f"/student/dashboard?error={msg}" if from_modal else f"/student/tugas?error={msg}"
        return RedirectResponse(url=target, status_code=302)

    if len(content) > 10 * 1024 * 1024:
        msg = urllib.parse.quote("Ukuran berkas melebihi batas maksimal 10 MB.")
        target = f"/student/dashboard?error={msg}" if from_modal else f"/student/tugas?error={msg}"
        return RedirectResponse(url=target, status_code=302)

    clean_uid = re.sub(r'[^a-zA-Z0-9_-]', '_', current_user.id)
    saved_filename = f"tugas_{tugas_id}_{clean_uid}_{int(time.time())}{ext}"
    saved_path = os.path.join(SUBMISSION_DIR, saved_filename)
    with open(saved_path, "wb") as f:
        f.write(content)

    existing_stmt = select(PengumpulanTugas).where(
        PengumpulanTugas.tugas_id == tugas_id,
        PengumpulanTugas.mahasiswa_id == current_user.id
    )
    sub = (await db.execute(existing_stmt)).scalar_one_or_none()
    if sub:
        sub.file_path = saved_path
        sub.waktu_kumpul = datetime.utcnow()
    else:
        new_sub = PengumpulanTugas(
            tugas_id=tugas_id,
            mahasiswa_id=current_user.id,
            file_path=saved_path,
            waktu_kumpul=datetime.utcnow()
        )
        db.add(new_sub)
    await db.commit()

    msg = urllib.parse.quote("Berkas tugas sesi perkuliahan berhasil dikumpulkan!" if from_modal else "Berkas tugas berhasil dikumpulkan!")
    target = f"/student/dashboard?msg={msg}" if from_modal else f"/student/tugas?msg={msg}"
    return RedirectResponse(url=target, status_code=302)

# --- 7. DAILY REVIEW (KUIS PENGULANGAN SPACED REPETITION) ---
@router.get("/daily-review", response_class=HTMLResponse)
async def student_daily_review_page(
    request: Request,
    tab: str = "saat_ini",
    page: int = 1,
    current_user: User = Depends(student_only),
    db: AsyncSession = Depends(get_db)
):
    now = datetime.utcnow()
    
    active_in_class_task = await get_student_active_in_class_task(db, current_user.id)
    if active_in_class_task:
        return RedirectResponse(url="/student/dashboard", status_code=303)

    # Schedules due for review now
    due_schedules = await get_student_due_schedules(db, current_user.id)

    # Upcoming schedules with countdown
    upcoming_stmt = select(Schedule).where(
        Schedule.student_id == current_user.id,
        Schedule.next_review > now
    ).order_by(Schedule.next_review.asc())
    upcoming_schedules_raw = (await db.execute(upcoming_stmt)).scalars().all()
    upcoming_schedules = await filter_and_cleanup_orphan_schedules(db, upcoming_schedules_raw)

    # Clean up any orphaned test attempts whose materials have been deleted
    await cleanup_orphan_test_attempts(db, current_user.id)

    # Daily Review History Pagination (10 per page)
    limit = 10
    offset = (page - 1) * limit
    
    count_stmt = select(func.count(TestAttempt.id)).where(
        TestAttempt.student_id == current_user.id,
        TestAttempt.segment_level.in_(["subchapter", "chapter", "module"])
    )
    total_history_count = (await db.execute(count_stmt)).scalar() or 0
    total_pages = max(1, (total_history_count + limit - 1) // limit)

    hist_stmt = (
        select(TestAttempt)
        .where(
            TestAttempt.student_id == current_user.id,
            TestAttempt.segment_level.in_(["subchapter", "chapter", "module"])
        )
        .order_by(TestAttempt.created_at.desc())
        .offset(offset)
        .limit(limit)
    )
    history_attempts = (await db.execute(hist_stmt)).scalars().all()

    return templates.TemplateResponse("student/daily_review.html", {
        "request": request,
        "current_user": current_user,
        "active_menu": "daily_review",
        "active_tab": tab if tab in ["saat_ini", "riwayat"] else "saat_ini",
        "due_schedules": due_schedules,
        "upcoming_schedules": upcoming_schedules,
        "history_attempts": history_attempts,
        "due_daily_review": bool(due_schedules),
        "current_page": page,
        "total_pages": total_pages
    })

@router.get("/daily-review/materi/{segment_level}/{segment_ref_id}", response_class=HTMLResponse)
async def student_daily_review_materi(
    segment_level: str, # 'subchapter', 'chapter', 'module'
    segment_ref_id: int,
    request: Request,
    current_user: User = Depends(student_only),
    db: AsyncSession = Depends(get_db)
):
    # Verifikasi Otorisasi Akses Kelas (Anti-IDOR)
    is_allowed = await verify_student_segment_access(db, current_user.id, segment_level, segment_ref_id)
    if not is_allowed and current_user.role != "admin":
        raise HTTPException(status_code=403, detail="Anda tidak terdaftar dalam kelas mata kuliah ini.")

    title = ""
    course_name = "Mata Kuliah"
    module_title = "Modul Pembelajaran"
    chapter_title = ""
    content_text = ""
    total_questions = 0

    if segment_level == "subchapter":
        sub_stmt = select(Subchapter).options(
            selectinload(Subchapter.chapter).selectinload(Chapter.module).selectinload(Module.perkuliahan).selectinload(Perkuliahan.mata_kuliah)
        ).where(Subchapter.id == segment_ref_id)
        sub = (await db.execute(sub_stmt)).scalar_one_or_none()
        if not sub:
            raise HTTPException(status_code=404, detail="Subbab materi tidak ditemukan.")
        title = f"{sub.order_number}. {sub.title}"
        content_text = sub.content_text or "Isi materi belum tersedia."
        if sub.chapter:
            chapter_title = f"Bab {sub.chapter.order_number}: {sub.chapter.title}"
            if sub.chapter.module:
                module_title = sub.chapter.module.title
                if sub.chapter.module.perkuliahan and sub.chapter.module.perkuliahan.mata_kuliah:
                    course_name = sub.chapter.module.perkuliahan.mata_kuliah.name

        q_cnt_stmt = select(func.count(Question.id)).where(Question.segment_level == "subchapter", Question.subchapter_id == segment_ref_id, Question.is_validated == True)
        total_questions = (await db.execute(q_cnt_stmt)).scalar() or 0

    elif segment_level == "chapter":
        chap_stmt = select(Chapter).options(
            selectinload(Chapter.subchapters),
            selectinload(Chapter.module).selectinload(Module.perkuliahan).selectinload(Perkuliahan.mata_kuliah)
        ).where(Chapter.id == segment_ref_id)
        chap = (await db.execute(chap_stmt)).scalar_one_or_none()
        if not chap:
            raise HTTPException(status_code=404, detail="Bab materi tidak ditemukan.")
        title = f"Bab {chap.order_number}: {chap.title}"
        chapter_title = title
        if chap.module:
            module_title = chap.module.title
            if chap.module.perkuliahan and chap.module.perkuliahan.mata_kuliah:
                course_name = chap.module.perkuliahan.mata_kuliah.name

        sub_texts = []
        for s in (chap.subchapters or []):
            if s.content_text and s.content_text.strip():
                sub_texts.append(f"### Subbab {s.order_number}: {s.title}\n\n{s.content_text.strip()}")
        content_text = "\n\n".join(sub_texts) if sub_texts else (chap.content_text or "Isi materi belum tersedia.")

        q_cnt_stmt = select(func.count(Question.id)).where(Question.segment_level == "chapter", Question.chapter_id == segment_ref_id, Question.is_validated == True)
        total_questions = (await db.execute(q_cnt_stmt)).scalar() or 0

    else: # module
        mod_stmt = select(Module).options(
            selectinload(Module.chapters).selectinload(Chapter.subchapters),
            selectinload(Module.perkuliahan).selectinload(Perkuliahan.mata_kuliah)
        ).where(Module.id == segment_ref_id)
        mod = (await db.execute(mod_stmt)).scalar_one_or_none()
        if not mod:
            raise HTTPException(status_code=404, detail="Modul materi tidak ditemukan.")
        title = f"Modul: {mod.title}"
        module_title = mod.title
        if mod.perkuliahan and mod.perkuliahan.mata_kuliah:
            course_name = mod.perkuliahan.mata_kuliah.name

        all_chap_texts = []
        for c in (mod.chapters or []):
            sub_texts = [f"Subbab {s.order_number}: {s.title}\n\n{s.content_text.strip()}" for s in (c.subchapters or []) if s.content_text and s.content_text.strip()]
            if sub_texts:
                all_chap_texts.append(f"## BAB {c.order_number}: {c.title}\n\n" + "\n\n".join(sub_texts))
        content_text = "\n\n".join(all_chap_texts) if all_chap_texts else (mod.content_text or "Isi materi belum tersedia.")

        q_cnt_stmt = select(func.count(Question.id)).where(Question.segment_level == "module", Question.module_id == segment_ref_id, Question.is_validated == True)
        total_questions = (await db.execute(q_cnt_stmt)).scalar() or 0

    sched_stmt = select(Schedule).where(
        Schedule.student_id == current_user.id,
        Schedule.segment_level == segment_level,
        Schedule.segment_ref_id == segment_ref_id
    )
    schedule = (await db.execute(sched_stmt)).scalar_one_or_none()
    active_in_class_task = await get_student_active_in_class_task(db, current_user.id)
    if active_in_class_task:
        return RedirectResponse(url="/student/dashboard", status_code=303)

    due_schedules = await get_student_due_schedules(db, current_user.id)

    duration_minutes = 15
    if segment_level == "subchapter":
        sub_d = (await db.execute(select(Subchapter.quiz_duration_minutes).where(Subchapter.id == segment_ref_id))).scalar_one_or_none()
        duration_minutes = sub_d or 15
    elif segment_level == "chapter":
        chap_d = (await db.execute(select(Chapter.quiz_duration_minutes).where(Chapter.id == segment_ref_id))).scalar_one_or_none()
        duration_minutes = chap_d or 30
    elif segment_level == "module":
        mod_d = (await db.execute(select(Module.quiz_duration_minutes).where(Module.id == segment_ref_id))).scalar_one_or_none()
        duration_minutes = mod_d or 60
    duration_minutes = max(5, min(120, duration_minutes))

    return templates.TemplateResponse("student/daily_review_materi.html", {
        "request": request,
        "current_user": current_user,
        "active_menu": "daily_review",
        "segment_level": segment_level,
        "segment_ref_id": segment_ref_id,
        "title": title,
        "chapter_title": chapter_title,
        "module_title": module_title,
        "course_name": course_name,
        "content_text": content_text,
        "total_questions": total_questions,
        "duration_minutes": duration_minutes,
        "schedule": schedule,
        "due_schedules": due_schedules,
        "due_daily_review": bool(due_schedules)
    })

@router.get("/api/check-in-class-task")
async def api_check_in_class_task(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(student_only)
):
    """
    Endpoint real-time untuk memeriksa apakah ada tugas sesi perkuliahan aktif
    yang memblokir layar mahasiswa.
    """
    task_info = await get_student_active_in_class_task(db, current_user.id)
    return JSONResponse({
        "status": "success",
        "has_active_task": bool(task_info),
        "task": task_info
    })
