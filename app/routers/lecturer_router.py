import os
import shutil
import json
import time
import asyncio
import re
import logging
import urllib.parse
from datetime import datetime
from typing import Optional

logger = logging.getLogger(__name__)
from fastapi import APIRouter, Depends, Request, Form, UploadFile, File, HTTPException, status
from fastapi.responses import HTMLResponse, RedirectResponse, JSONResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy import select, func, delete, update, or_
from sqlalchemy.orm import selectinload
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models import (
    User, Kelas, MahasiswaKelas, MataKuliah, Perkuliahan,
    Module, Chapter, Subchapter, Question, QuizAttempt, TestAttempt, Schedule, Reflection,
    Tugas, PengumpulanTugas
)
from app.auth import require_role
from app.services.extractor import extract_text_from_file, clean_extracted_text
from app.services.ai_generator import (
    generate_questions_indobert, load_staging_questions, save_staging_questions
)
from app.services.segmentation import extract_structure, group_into_bab_subbab
from app.services.essay_scorer import compute_text_embedding, compute_text_embeddings_batch

async def async_compute_embedding(text: str) -> str:
    """Run IndoBERT embedding in a thread pool to avoid blocking the async event loop."""
    vec = await asyncio.to_thread(compute_text_embedding, text)
    return json.dumps(vec)

async def async_compute_embeddings_batch(texts: list[str]) -> list[str]:
    """Run batch IndoBERT embedding in a thread pool for maximum performance."""
    vecs = await asyncio.to_thread(compute_text_embeddings_batch, texts)
    return [json.dumps(v) for v in vecs]

router = APIRouter(prefix="/lecturer", tags=["Dosen Workspace"])
templates = Jinja2Templates(directory="app/templates")
from app.timezone import register_timezone_filters, to_local_datetime, to_utc_datetime, format_datetime, format_date, is_within_schedule
register_timezone_filters(templates)

dosen_only = require_role(["dosen"])
UPLOAD_DIR = os.path.join("storage", "uploads")
os.makedirs(UPLOAD_DIR, exist_ok=True)

@router.get("/profile")
async def lecturer_profile_redirect(current_user: User = Depends(dosen_only)):
    return RedirectResponse(url=f"/admin/users/{current_user.id}/profile", status_code=302)

# --- 1. DASHBOARD ---
@router.get("/dashboard", response_class=HTMLResponse)
async def lecturer_dashboard(
    request: Request,
    current_user: User = Depends(dosen_only),
    db: AsyncSession = Depends(get_db)
):
    try:
        # Fetch assigned Perkuliahan
        p_stmt = select(Perkuliahan).where(Perkuliahan.lecturer_id == current_user.id).options(
            selectinload(Perkuliahan.mata_kuliah),
            selectinload(Perkuliahan.kelas),
            selectinload(Perkuliahan.modules)
        )
        perkuliahan_list = (await db.execute(p_stmt)).scalars().all()
        p_ids = [p.id for p in perkuliahan_list]
        kelas_ids = list(set([p.kelas_id for p in perkuliahan_list if p.kelas_id is not None]))

        total_classes = len(kelas_ids)
        total_courses = len(set([p.mata_kuliah_id for p in perkuliahan_list if p.mata_kuliah_id is not None]))

        # Kumpulkan seluruh ID mahasiswa yang terdaftar di kelas-kelas yang diampu dosen ini
        mhs_ids = []
        if kelas_ids:
            mhs_stmt = select(MahasiswaKelas.mahasiswa_id).where(MahasiswaKelas.kelas_id.in_(kelas_ids))
            mhs_ids = (await db.execute(mhs_stmt)).scalars().all()

        # Ambil seluruh riwayat pengerjaan ujian / kuis (TestAttempt) dari mahasiswa-mahasiswa tersebut
        attempts = []
        if mhs_ids:
            att_stmt = select(TestAttempt).where(TestAttempt.student_id.in_(mhs_ids))
            attempts = (await db.execute(att_stmt)).scalars().all()

        has_attempts = bool(attempts)

        # Hitung rata-rata retensi memori riil seluruh mahasiswa
        if attempts:
            retention_score = round(sum(a.score_percentage for a in attempts) / len(attempts), 1)
            high_count = sum(1 for a in attempts if a.score_percentage >= 85)
            mid_count = sum(1 for a in attempts if 70 <= a.score_percentage < 85)
            low_count = sum(1 for a in attempts if a.score_percentage < 70)
            total_att = len(attempts)
            dist_data = [
                round((high_count / total_att) * 100),
                round((mid_count / total_att) * 100),
                round((low_count / total_att) * 100)
            ]
        else:
            retention_score = 0.0
            dist_data = [0, 0, 0]

        # Hitung rata-rata skor per kelas / perkuliahan untuk chart
        chart_labels = []
        chart_data = []
        for p in perkuliahan_list:
            mk_code = p.mata_kuliah.kode_mk if (p.mata_kuliah and p.mata_kuliah.kode_mk) else "MK"
            kls_name = p.kelas.name if (p.kelas and p.kelas.name) else "Kelas"
            label = f"{mk_code} ({kls_name})"
            chart_labels.append(label)
            
            # Ambil mahasiswa di kelas spesifik ini
            avg_p = 0.0
            if p.kelas_id:
                class_mhs_stmt = select(MahasiswaKelas.mahasiswa_id).where(MahasiswaKelas.kelas_id == p.kelas_id)
                class_mhs_ids = (await db.execute(class_mhs_stmt)).scalars().all()
                if class_mhs_ids:
                    class_attempts = [a for a in attempts if a.student_id in class_mhs_ids]
                    if class_attempts:
                        avg_p = round(sum(a.score_percentage for a in class_attempts) / len(class_attempts), 1)
            chart_data.append(avg_p)

        if not chart_labels:
            chart_labels = ["Belum Ada Penugasan"]
            chart_data = [0.0]

        benchmark_data = [75.0] * len(chart_labels)

        # Count pending task submissions to grade
        tugas_to_grade = 0
        if p_ids:
            t_stmt = select(func.count(PengumpulanTugas.id)).join(Tugas).where(
                Tugas.perkuliahan_id.in_(p_ids),
                PengumpulanTugas.nilai.is_(None)
            )
            tugas_to_grade = (await db.execute(t_stmt)).scalar() or 0
    except Exception as e:
        import traceback
        print(f"[Lecturer Dashboard Error] {e}")
        traceback.print_exc()
        perkuliahan_list = []
        chart_labels = ["Belum Ada Penugasan"]
        chart_data = [0.0]
        benchmark_data = [75.0]
        dist_data = [0, 0, 0]
        has_attempts = False
        retention_score = 0.0
        total_classes = 0
        total_courses = 0
        tugas_to_grade = 0

    return templates.TemplateResponse("lecturer/dashboard.html", {
        "request": request,
        "current_user": current_user,
        "active_menu": "dashboard",
        "perkuliahan_list": perkuliahan_list,
        "chart_labels": chart_labels,
        "chart_data": chart_data,
        "benchmark_data": benchmark_data,
        "dist_data": dist_data,
        "has_attempts": has_attempts,
        "metrics": {
            "retention_score": retention_score,
            "total_classes": total_classes,
            "total_courses": total_courses,
            "tugas_to_grade": tugas_to_grade
        }
    })

# --- 2. KELAS ---
@router.get("/kelas", response_class=HTMLResponse)
async def lecturer_kelas_list(
    request: Request,
    mk_id: Optional[int] = None,
    current_user: User = Depends(dosen_only),
    db: AsyncSession = Depends(get_db)
):
    stmt = select(Perkuliahan).where(Perkuliahan.lecturer_id == current_user.id).options(
        selectinload(Perkuliahan.mata_kuliah),
        selectinload(Perkuliahan.kelas),
        selectinload(Perkuliahan.modules)
    )
    if mk_id:
        stmt = stmt.where(Perkuliahan.mata_kuliah_id == mk_id)

    perkuliahan_list = (await db.execute(stmt)).scalars().all()

    # Get distinct list of courses taught by this lecturer for filter
    all_p_stmt = select(Perkuliahan).where(Perkuliahan.lecturer_id == current_user.id).options(selectinload(Perkuliahan.mata_kuliah))
    all_perkuliahans = (await db.execute(all_p_stmt)).scalars().all()
    courses = list({p.mata_kuliah for p in all_perkuliahans if p.mata_kuliah})

    return templates.TemplateResponse("lecturer/kelas.html", {
        "request": request,
        "current_user": current_user,
        "active_menu": "kelas",
        "perkuliahan_list": perkuliahan_list,
        "courses": courses,
        "selected_mk_id": mk_id
    })

@router.get("/kelas/{perkuliahan_id}", response_class=HTMLResponse)
async def lecturer_kelas_detail(
    perkuliahan_id: int,
    request: Request,
    tab: Optional[str] = "kelas",
    current_user: User = Depends(dosen_only),
    db: AsyncSession = Depends(get_db)
):
    p_stmt = select(Perkuliahan).where(
        Perkuliahan.id == perkuliahan_id,
        Perkuliahan.lecturer_id == current_user.id
    ).options(
        selectinload(Perkuliahan.mata_kuliah),
        selectinload(Perkuliahan.kelas),
        selectinload(Perkuliahan.modules).selectinload(Module.chapters).selectinload(Chapter.subchapters)
    )
    p = (await db.execute(p_stmt)).scalar_one_or_none()
    if not p:
        return RedirectResponse(url="/lecturer/kelas?msg=Penugasan+Perkuliahan+tidak+ditemukan+atau+telah+dibatalkan", status_code=302)

    # Enrolled students in class
    mhs_stmt = select(MahasiswaKelas).where(MahasiswaKelas.kelas_id == p.kelas_id).options(
        selectinload(MahasiswaKelas.mahasiswa)
    )
    memberships = (await db.execute(mhs_stmt)).scalars().all()
    student_ids = [m.mahasiswa_id for m in memberships if m.mahasiswa_id]

    # Collect all material segment IDs for this perkuliahan
    sub_ids = []
    chap_ids = []
    mod_ids = []
    for mod in p.modules:
        mod_ids.append(mod.id)
        for chap in mod.chapters:
            chap_ids.append(chap.id)
            for sub in chap.subchapters:
                sub_ids.append(sub.id)

    # Fetch recent exam completion activities by enrolled students for this class/course
    activities = []
    if student_ids:
        active_conditions = []
        if sub_ids:
            active_conditions.append((TestAttempt.segment_level == "subchapter") & (TestAttempt.segment_ref_id.in_(sub_ids)))
        if chap_ids:
            active_conditions.append((TestAttempt.segment_level == "chapter") & (TestAttempt.segment_ref_id.in_(chap_ids)))
        if mod_ids:
            active_conditions.append((TestAttempt.segment_level == "module") & (TestAttempt.segment_ref_id.in_(mod_ids)))
        if p.mata_kuliah:
            active_conditions.append(TestAttempt.course_name == p.mata_kuliah.name)

        if active_conditions:
            act_stmt = select(TestAttempt).where(
                TestAttempt.student_id.in_(student_ids),
                or_(*active_conditions)
            ).options(
                selectinload(TestAttempt.student)
            ).order_by(TestAttempt.created_at.desc()).limit(100)
            
            activities = (await db.execute(act_stmt)).scalars().all()
        else:
            act_stmt = select(TestAttempt).where(
                TestAttempt.student_id.in_(student_ids)
            ).options(
                selectinload(TestAttempt.student)
            ).order_by(TestAttempt.created_at.desc()).limit(100)
            activities = (await db.execute(act_stmt)).scalars().all()

    return templates.TemplateResponse("lecturer/kelas_detail.html", {
        "request": request,
        "current_user": current_user,
        "active_menu": "kelas",
        "perkuliahan": p,
        "memberships": memberships,
        "activities": activities,
        "active_tab": tab or "kelas"
    })

# --- 3. MATAKULIAH & 3-COLUMN DETAIL WORKSPACE ---
@router.get("/matakuliah", response_class=HTMLResponse)
async def lecturer_matakuliah_list(
    request: Request,
    current_user: User = Depends(dosen_only),
    db: AsyncSession = Depends(get_db)
):
    stmt = select(Perkuliahan).where(Perkuliahan.lecturer_id == current_user.id).options(
        selectinload(Perkuliahan.mata_kuliah),
        selectinload(Perkuliahan.kelas),
        selectinload(Perkuliahan.modules)
    )
    perkuliahan_list = (await db.execute(stmt)).scalars().all()
    
    # If only 1 perkuliahan exists, redirect directly to detail page
    if len(perkuliahan_list) == 1:
        return RedirectResponse(url=f"/lecturer/matakuliah/{perkuliahan_list[0].id}", status_code=302)

    return templates.TemplateResponse("lecturer/matakuliah.html", {
        "request": request,
        "current_user": current_user,
        "active_menu": "matakuliah",
        "perkuliahan_list": perkuliahan_list
    })

async def get_generated_exams_map(db: AsyncSession, perkuliahan: Perkuliahan) -> dict:
    generated = {}
    if not perkuliahan or not perkuliahan.modules:
        return generated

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
        db_questions = (await db.execute(q_stmt)).scalars().all()

        for q in db_questions:
            if q.segment_level == "subchapter" and q.subchapter_id:
                key = f"subchapter_{q.subchapter_id}"
            elif q.segment_level == "chapter" and q.chapter_id:
                key = f"chapter_{q.chapter_id}"
            elif q.segment_level == "module" and q.module_id:
                key = f"module_{q.module_id}"
            else:
                continue

            if key not in generated:
                generated[key] = {"count": 0, "status": "validated"}
            generated[key]["count"] += 1

    # Check Staging JSON files
    for m in perkuliahan.modules:
        staging_drafts = load_staging_questions(m.id)
        for s_q in staging_drafts:
            seg_level = s_q.get("segment_level", "subchapter")
            ref_id = s_q.get("segment_ref_id")
            if not ref_id:
                continue

            key = f"{seg_level}_{ref_id}"
            if key not in generated:
                generated[key] = {"count": 0, "status": "staging"}
            generated[key]["count"] += 1

    return generated

# --- 3. DETAIL MATAKULIAH & MATERIAL WORKSPACE ---
@router.get("/matakuliah/{perkuliahan_id}", response_class=HTMLResponse)
async def lecturer_matakuliah_detail(
    perkuliahan_id: int,
    request: Request,
    active_sub_id: Optional[int] = None,
    current_user: User = Depends(dosen_only),
    db: AsyncSession = Depends(get_db)
):
    p_stmt = select(Perkuliahan).where(
        Perkuliahan.id == perkuliahan_id,
        Perkuliahan.lecturer_id == current_user.id
    ).options(
        selectinload(Perkuliahan.mata_kuliah),
        selectinload(Perkuliahan.kelas),
        selectinload(Perkuliahan.modules).selectinload(Module.chapters).selectinload(Chapter.subchapters),
        selectinload(Perkuliahan.modules).selectinload(Module.questions)
    )
    p = (await db.execute(p_stmt)).scalar_one_or_none()
    if not p:
        return RedirectResponse(url="/lecturer/kelas?msg=Penugasan+perkuliahan+tidak+ditemukan+atau+telah+dibatalkan", status_code=302)

    active_sub = None
    if active_sub_id:
        sub_stmt = select(Subchapter).where(Subchapter.id == active_sub_id)
        active_sub = (await db.execute(sub_stmt)).scalar_one_or_none()

    # Load staging questions if available
    staging_questions = []
    if p.modules:
        staging_questions = load_staging_questions(p.modules[0].id)

    generated_exams = await get_generated_exams_map(db, p)

    return templates.TemplateResponse("lecturer/matakuliah_detail.html", {
        "request": request,
        "current_user": current_user,
        "active_menu": "matakuliah",
        "perkuliahan": p,
        "active_sub": active_sub,
        "staging_questions": staging_questions,
        "generated_exams": generated_exams
    })

@router.get("/materi/{subchapter_id}", response_class=HTMLResponse)
async def lecturer_materi_detail(
    subchapter_id: int,
    request: Request,
    view: str = "materi", # 'materi' or 'exam'
    segment_level: Optional[str] = None, # 'subchapter', 'chapter', 'module'
    segment_ref_id: Optional[int] = None,
    current_user: User = Depends(dosen_only),
    db: AsyncSession = Depends(get_db)
):
    sub_stmt = select(Subchapter).where(Subchapter.id == subchapter_id).options(
        selectinload(Subchapter.chapter).selectinload(Chapter.module).selectinload(Module.perkuliahan).selectinload(Perkuliahan.mata_kuliah),
        selectinload(Subchapter.chapter).selectinload(Chapter.module).selectinload(Module.perkuliahan).selectinload(Perkuliahan.modules).selectinload(Module.chapters).selectinload(Chapter.subchapters)
    )
    subchapter = (await db.execute(sub_stmt)).scalar_one_or_none()
    if not subchapter:
        raise HTTPException(status_code=404, detail="Subbab materi tidak ditemukan.")

    chapter = subchapter.chapter
    module = chapter.module
    perkuliahan = module.perkuliahan

    # Verifikasi Otorisasi Akses Pengampu (Anti-IDOR)
    if perkuliahan.lecturer_id != current_user.id and current_user.role != "admin":
        raise HTTPException(status_code=403, detail="Anda tidak memiliki hak akses mengelola materi mata kuliah ini.")

    staging_questions = load_staging_questions(module.id)
    generated_exams = await get_generated_exams_map(db, perkuliahan)

    # Fetch active questions for the requested exam segment if view == 'exam'
    exam_questions = []
    exam_title = ""
    current_exam_duration = 15
    if view == "exam" and segment_level and segment_ref_id:
        if segment_level == "subchapter":
            s_item = (await db.execute(select(Subchapter).where(Subchapter.id == segment_ref_id))).scalar_one_or_none()
            exam_title = f"Ujian Subbab: {s_item.title}" if s_item else "Ujian Subbab"
            current_exam_duration = s_item.quiz_duration_minutes if (s_item and s_item.quiz_duration_minutes) else 15
        elif segment_level == "chapter":
            c_item = (await db.execute(select(Chapter).where(Chapter.id == segment_ref_id))).scalar_one_or_none()
            exam_title = f"Ujian Bab {c_item.order_number}: {c_item.title}" if c_item else "Ujian Bab"
            current_exam_duration = c_item.quiz_duration_minutes if (c_item and c_item.quiz_duration_minutes) else 30
        else:
            m_item = (await db.execute(select(Module).where(Module.id == segment_ref_id))).scalar_one_or_none()
            exam_title = f"Ujian Modul: {m_item.title}" if m_item else "Ujian Modul"
            current_exam_duration = m_item.quiz_duration_minutes if (m_item and m_item.quiz_duration_minutes) else 60

        # 1. Staging questions filtered for this segment
        for index, q in enumerate(staging_questions):
            s_lvl = q.get("segment_level", "subchapter")
            s_ref = q.get("segment_ref_id")
            if s_lvl == segment_level and (s_ref == segment_ref_id or (segment_level == "module" and s_ref == module.id)):
                q_copy = dict(q)
                q_copy["source"] = "staging"
                q_copy["draft_index"] = index
                exam_questions.append(q_copy)

        # 2. Database committed questions for this segment
        q_db_stmt = select(Question).where(
            Question.segment_level == segment_level
        )
        if segment_level == "subchapter":
            q_db_stmt = q_db_stmt.where(Question.subchapter_id == segment_ref_id)
        elif segment_level == "chapter":
            q_db_stmt = q_db_stmt.where(Question.chapter_id == segment_ref_id)
        else:
            q_db_stmt = q_db_stmt.where(Question.module_id == segment_ref_id)

        db_q_list = (await db.execute(q_db_stmt)).scalars().all()
        for q in db_q_list:
            opts = []
            if q.options:
                try: opts = json.loads(q.options)
                except Exception: opts = [q.options]
            exam_questions.append({
                "id": q.id,
                "source": "db",
                "segment_level": q.segment_level,
                "question_type": q.question_type,
                "question_text": q.question_text,
                "options": opts,
                "correct_option": q.correct_option,
                "answer_key": q.answer_key,
                "is_validated": q.is_validated
            })

    return templates.TemplateResponse("lecturer/materi_detail.html", {
        "request": request,
        "current_user": current_user,
        "active_menu": "matakuliah",
        "subchapter": subchapter,
        "chapter": chapter,
        "module": module,
        "perkuliahan": perkuliahan,
        "staging_questions": staging_questions,
        "generated_exams": generated_exams,
        "view": view,
        "segment_level": segment_level,
        "segment_ref_id": segment_ref_id,
        "exam_title": exam_title,
        "exam_questions": exam_questions,
        "current_exam_duration": current_exam_duration
    })

# --- QUESTION OPERATIONS (VALIDATE, EDIT, DELETE, ADD MANUAL) ---

@router.post("/questions/single_validate")
async def single_validate_question(
    module_id: int = Form(...),
    perkuliahan_id: int = Form(...),
    subchapter_id: int = Form(...),
    segment_level: str = Form(...),
    segment_ref_id: int = Form(...),
    draft_index: Optional[int] = Form(None),
    question_id: Optional[int] = Form(None),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(dosen_only)
):
    if draft_index is not None:
        drafts = load_staging_questions(module_id)
        if 0 <= draft_index < len(drafts):
            q = drafts[draft_index]
            if q.get("status") == "rejected":
                msg = urllib.parse.quote("Soal berstatus ditolak (reject) tidak dapat divalidasi.")
                return RedirectResponse(
                    url=f"/lecturer/materi/{subchapter_id}?view=exam&segment_level={segment_level}&segment_ref_id={segment_ref_id}&error={msg}",
                    status_code=302
                )
            clean_q = (q.get("question_text") or "").strip()
            if not (1 <= len(clean_q) <= 500):
                msg = urllib.parse.quote("Panjang teks soal harus antara 1 sampai 500 karakter.")
                return RedirectResponse(
                    url=f"/lecturer/materi/{subchapter_id}?view=exam&segment_level={segment_level}&segment_ref_id={segment_ref_id}&error={msg}",
                    status_code=302
                )
            if q.get("question_type") == "essay":
                clean_key = (q.get("answer_key") or "").strip()
                if not (1 <= len(clean_key) <= 1000):
                    msg = urllib.parse.quote("Panjang kunci jawaban esai harus antara 1 sampai 1000 karakter.")
                    return RedirectResponse(
                        url=f"/lecturer/materi/{subchapter_id}?view=exam&segment_level={segment_level}&segment_ref_id={segment_ref_id}&error={msg}",
                        status_code=302
                    )
            q["status"] = "validated"
            q["is_validated"] = True
            save_staging_questions(module_id, drafts)
    elif question_id:
        q_item = (await db.execute(select(Question).where(Question.id == question_id))).scalar_one_or_none()
        if q_item:
            clean_q = (q_item.question_text or "").strip()
            if not (1 <= len(clean_q) <= 500):
                msg = urllib.parse.quote("Panjang teks soal harus antara 1 sampai 500 karakter.")
                return RedirectResponse(
                    url=f"/lecturer/materi/{subchapter_id}?view=exam&segment_level={segment_level}&segment_ref_id={segment_ref_id}&error={msg}",
                    status_code=302
                )
            if q_item.question_type == "essay":
                clean_key = (q_item.answer_key or "").strip()
                if not (1 <= len(clean_key) <= 1000):
                    msg = urllib.parse.quote("Panjang kunci jawaban esai harus antara 1 sampai 1000 karakter.")
                    return RedirectResponse(
                        url=f"/lecturer/materi/{subchapter_id}?view=exam&segment_level={segment_level}&segment_ref_id={segment_ref_id}&error={msg}",
                        status_code=302
                    )
            q_item.is_validated = True
            await db.commit()

    return RedirectResponse(
        url=f"/lecturer/materi/{subchapter_id}?view=exam&segment_level={segment_level}&segment_ref_id={segment_ref_id}",
        status_code=302
    )

@router.post("/questions/validate_all")
async def validate_all_questions(
    module_id: int = Form(...),
    perkuliahan_id: int = Form(...),
    subchapter_id: int = Form(...),
    segment_level: str = Form(...),
    segment_ref_id: int = Form(...),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(dosen_only)
):
    drafts = load_staging_questions(module_id)
    changed = False
    for q in drafts:
        s_lvl = q.get("segment_level", "subchapter")
        s_ref = q.get("segment_ref_id")
        if s_lvl == segment_level and (s_ref == segment_ref_id or (segment_level == "module" and s_ref == module_id)):
            if q.get("status") != "rejected":
                q["status"] = "validated"
                q["is_validated"] = True
                changed = True
    if changed:
        save_staging_questions(module_id, drafts)

    q_db_stmt = update(Question).where(Question.segment_level == segment_level)
    if segment_level == "subchapter":
        q_db_stmt = q_db_stmt.where(Question.subchapter_id == segment_ref_id)
    elif segment_level == "chapter":
        q_db_stmt = q_db_stmt.where(Question.chapter_id == segment_ref_id)
    else:
        q_db_stmt = q_db_stmt.where(Question.module_id == segment_ref_id)
    q_db_stmt = q_db_stmt.values(is_validated=True)
    await db.execute(q_db_stmt)
    await db.commit()

    return RedirectResponse(
        url=f"/lecturer/materi/{subchapter_id}?view=exam&segment_level={segment_level}&segment_ref_id={segment_ref_id}",
        status_code=302
    )

@router.post("/questions/commit_all")
async def commit_all_questions(
    module_id: int = Form(...),
    perkuliahan_id: int = Form(...),
    subchapter_id: int = Form(...),
    segment_level: str = Form(...),
    segment_ref_id: int = Form(...),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(dosen_only)
):
    drafts = load_staging_questions(module_id)
    remaining_drafts = []
    to_commit = []

    for q in drafts:
        s_lvl = q.get("segment_level", "subchapter")
        s_ref = q.get("segment_ref_id")
        if s_lvl == segment_level and (s_ref == segment_ref_id or (segment_level == "module" and s_ref == module_id)):
            to_commit.append(q)
        else:
            remaining_drafts.append(q)

    # BVA D07 Check: Jumlah Soal (JS >= 1)
    if len(to_commit) < 1:
        msg = urllib.parse.quote("Tidak dapat mempublikasikan materi ujian tanpa butir soal (minimal 1 soal).")
        return RedirectResponse(
            url=f"/lecturer/materi/{subchapter_id}?view=exam&segment_level={segment_level}&segment_ref_id={segment_ref_id}&error={msg}",
            status_code=302
        )

    # BVA D07 Check: Status Validasi Seluruh Soal (SV)
    unvalidated = [q for q in to_commit if not q.get("is_validated") or q.get("status") != "validated"]
    if unvalidated:
        msg = urllib.parse.quote("Seluruh butir soal harus berstatus divalidasi terlebih dahulu sebelum dipublikasikan ke mahasiswa.")
        return RedirectResponse(
            url=f"/lecturer/materi/{subchapter_id}?view=exam&segment_level={segment_level}&segment_ref_id={segment_ref_id}&error={msg}",
            status_code=302
        )

    essay_count = sum(1 for q in to_commit if q.get("question_type") == "essay")
    pg_count = len(to_commit) - essay_count
    print(f"\n{'='*60}")
    print(f"[Commit All] [BUSY] Memulai commit {len(to_commit)} soal (PG: {pg_count}, Esai: {essay_count})")
    print(f"[Commit All]    Segmen: {segment_level} ID={segment_ref_id}")
    t_total = time.time()

    # Pre-extract batch embeddings for all essay questions in one single pass
    essay_keys = [q.get("answer_key", "") for q in to_commit if q.get("question_type") == "essay" and q.get("answer_key")]
    essay_embeddings_map = {}
    if essay_keys:
        batch_vecs_json = await async_compute_embeddings_batch(essay_keys)
        for key_text, vec_json in zip(essay_keys, batch_vecs_json):
            essay_embeddings_map[key_text] = vec_json

    sub_id = segment_ref_id if segment_level == "subchapter" else None
    chap_id = segment_ref_id if segment_level == "chapter" else None
    mod_id = module_id if segment_level == "module" else None

    for i, q in enumerate(to_commit, 1):
        options_json = json.dumps(q.get("options")) if q.get("options") else None
        embedding_json = None
        if q.get("question_type") == "essay" and q.get("answer_key"):
            embedding_json = essay_embeddings_map.get(q.get("answer_key"))

        new_q = Question(
            segment_level=segment_level,
            subchapter_id=sub_id,
            chapter_id=chap_id,
            module_id=mod_id,
            question_type=q.get("question_type", "pg"),
            question_text=q.get("question_text", ""),
            options=options_json,
            correct_option=q.get("correct_option"),
            answer_key=q.get("answer_key"),
            answer_embedding=embedding_json,
            is_validated=True
        )
        db.add(new_q)

    await db.commit()
    save_staging_questions(module_id, remaining_drafts)
    elapsed = time.time() - t_total
    print(f"[Commit All] [OK] Selesai! {len(to_commit)} soal berhasil dipublikasikan ke database ({elapsed:.2f}s)")
    print(f"{'='*60}\n")

    return RedirectResponse(
        url=f"/lecturer/materi/{subchapter_id}?view=exam&segment_level={segment_level}&segment_ref_id={segment_ref_id}",
        status_code=302
    )

@router.post("/questions/single_commit")
async def single_commit_question(
    module_id: int = Form(...),
    perkuliahan_id: int = Form(...),
    subchapter_id: int = Form(...),
    segment_level: str = Form(...),
    segment_ref_id: int = Form(...),
    draft_index: int = Form(...),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(dosen_only)
):
    drafts = load_staging_questions(module_id)
    if 0 <= draft_index < len(drafts):
        q = drafts[draft_index]
        options_json = json.dumps(q.get("options")) if q.get("options") else None

        embedding_json = None
        if q.get("question_type") == "essay" and q.get("answer_key"):
            print(f"\n[Commit Single] [BUSY] Ekstraksi IndoBERT Embedding soal esai...")
            t0 = time.time()
            embedding_json = await async_compute_embedding(q.get("answer_key"))
            print(f"[Commit Single] [OK] Embedding selesai ({time.time() - t0:.3f}s)")
        else:
            print(f"[Commit Single] [+] Menyimpan soal PG ke database...")

        sub_id = q.get("segment_ref_id") if q.get("segment_level") == "subchapter" else None
        chap_id = q.get("segment_ref_id") if q.get("segment_level") == "chapter" else None
        mod_id = module_id if q.get("segment_level") == "module" else None

        new_q = Question(
            segment_level=q.get("segment_level", "subchapter"),
            subchapter_id=sub_id,
            chapter_id=chap_id,
            module_id=mod_id,
            question_type=q.get("question_type", "pg"),
            question_text=q.get("question_text", ""),
            options=options_json,
            correct_option=q.get("correct_option"),
            answer_key=q.get("answer_key"),
            answer_embedding=embedding_json,
            is_validated=True
        )
        db.add(new_q)
        await db.commit()

        # Remove committed question from staging draft list
        drafts.pop(draft_index)
        save_staging_questions(module_id, drafts)
        print(f"[Commit Single] [OK] Soal berhasil dipublikasikan & dihapus dari staging.\n")

    return RedirectResponse(
        url=f"/lecturer/materi/{subchapter_id}?view=exam&segment_level={segment_level}&segment_ref_id={segment_ref_id}",
        status_code=302
    )

@router.post("/questions/single_edit")
async def single_edit_question(
    module_id: int = Form(...),
    perkuliahan_id: int = Form(...),
    subchapter_id: int = Form(...),
    segment_level: str = Form(...),
    segment_ref_id: int = Form(...),
    draft_index: Optional[int] = Form(None),
    question_id: Optional[int] = Form(None),
    question_text: str = Form(...),
    correct_option: Optional[str] = Form(None),
    options_raw: Optional[str] = Form(None),
    answer_key: Optional[str] = Form(None),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(dosen_only)
):
    clean_q_text = question_text.strip()
    if not (1 <= len(clean_q_text) <= 500):
        msg = urllib.parse.quote("Panjang perubahan teks soal harus antara 1 sampai 500 karakter.")
        return RedirectResponse(
            url=f"/lecturer/materi/{subchapter_id}?view=exam&segment_level={segment_level}&segment_ref_id={segment_ref_id}&error={msg}",
            status_code=302
        )

    parsed_opts = []
    if options_raw is not None:
        parsed_opts = [opt.strip() for opt in options_raw.replace("\r\n", "\n").split("\n") if opt.strip()]

    # BVA D04 Check: Opsi jawaban pilihan ganda (OJ) tidak boleh kosong jika tipe soal PG
    is_pg = False
    if draft_index is not None:
        drafts = load_staging_questions(module_id)
        if 0 <= draft_index < len(drafts):
            is_pg = drafts[draft_index].get("question_type") == "pg"
    elif question_id:
        q_item_check = (await db.execute(select(Question).where(Question.id == question_id))).scalar_one_or_none()
        if q_item_check:
            is_pg = q_item_check.question_type == "pg"

    if is_pg and options_raw is not None:
        if len(parsed_opts) < 2:
            msg = urllib.parse.quote("Opsi jawaban pilihan ganda tidak boleh kosong dan harus memiliki minimal 2 opsi.")
            return RedirectResponse(
                url=f"/lecturer/materi/{subchapter_id}?view=exam&segment_level={segment_level}&segment_ref_id={segment_ref_id}&error={msg}",
                status_code=302
            )

    if draft_index is not None:
        drafts = load_staging_questions(module_id)
        if 0 <= draft_index < len(drafts):
            drafts[draft_index]["question_text"] = clean_q_text
            if correct_option: drafts[draft_index]["correct_option"] = correct_option.strip()
            if parsed_opts: drafts[draft_index]["options"] = parsed_opts
            if answer_key: drafts[draft_index]["answer_key"] = answer_key.strip()
            save_staging_questions(module_id, drafts)
            print(f"[Edit Soal] [OK] Staging draft #{draft_index} berhasil diperbarui.")
    elif question_id:
        q_item = (await db.execute(select(Question).where(Question.id == question_id))).scalar_one_or_none()
        if q_item:
            q_item.question_text = clean_q_text
            if correct_option: q_item.correct_option = correct_option.strip()
            if parsed_opts: q_item.options = json.dumps(parsed_opts)
            if answer_key:
                q_item.answer_key = answer_key.strip()
                print(f"[Edit Soal] [BUSY] Menghitung ulang IndoBERT Embedding untuk kunci esai yang diperbarui...")
                t0 = time.time()
                q_item.answer_embedding = await async_compute_embedding(answer_key.strip())
                print(f"[Edit Soal] [OK] Embedding esai diperbarui ({time.time() - t0:.3f}s)")
            await db.commit()
            print(f"[Edit Soal] [OK] Soal DB ID={question_id} berhasil diperbarui.")

    return RedirectResponse(
        url=f"/lecturer/materi/{subchapter_id}?view=exam&segment_level={segment_level}&segment_ref_id={segment_ref_id}",
        status_code=302
    )

@router.post("/questions/single_reject")
async def single_reject_question(
    module_id: int = Form(...),
    perkuliahan_id: int = Form(...),
    subchapter_id: int = Form(...),
    segment_level: str = Form(...),
    segment_ref_id: int = Form(...),
    draft_index: Optional[int] = Form(None),
    question_id: Optional[int] = Form(None),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(dosen_only)
):
    if draft_index is not None:
        drafts = load_staging_questions(module_id)
        if 0 <= draft_index < len(drafts):
            drafts[draft_index]["status"] = "rejected"
            drafts[draft_index]["is_validated"] = False
            save_staging_questions(module_id, drafts)
    elif question_id:
        q_item = (await db.execute(select(Question).where(Question.id == question_id))).scalar_one_or_none()
        if q_item:
            q_item.is_validated = False
            await db.commit()

    msg = urllib.parse.quote("Butir soal berhasil ditolak (reject).")
    return RedirectResponse(
        url=f"/lecturer/materi/{subchapter_id}?view=exam&segment_level={segment_level}&segment_ref_id={segment_ref_id}&msg={msg}",
        status_code=302
    )

@router.post("/questions/single_delete")
async def single_delete_question(
    module_id: int = Form(...),
    perkuliahan_id: int = Form(...),
    subchapter_id: int = Form(...),
    segment_level: str = Form(...),
    segment_ref_id: int = Form(...),
    draft_index: Optional[int] = Form(None),
    question_id: Optional[int] = Form(None),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(dosen_only)
):
    if draft_index is not None:
        drafts = load_staging_questions(module_id)
        if 0 <= draft_index < len(drafts):
            drafts.pop(draft_index)
            save_staging_questions(module_id, drafts)
    elif question_id:
        await db.execute(delete(Question).where(Question.id == question_id))
        await db.commit()

    return RedirectResponse(
        url=f"/lecturer/materi/{subchapter_id}?view=exam&segment_level={segment_level}&segment_ref_id={segment_ref_id}",
        status_code=302
    )

@router.post("/questions/add_manual")
async def add_manual_question(
    module_id: int = Form(...),
    perkuliahan_id: int = Form(...),
    subchapter_id: int = Form(...),
    segment_level: str = Form(...),
    segment_ref_id: int = Form(...),
    question_type: str = Form(...),
    question_text: str = Form(...),
    correct_option: Optional[str] = Form(None),
    options_raw: Optional[str] = Form(None),
    answer_key: Optional[str] = Form(None),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(dosen_only)
):
    from datetime import datetime
    clean_q_text = question_text.strip()
    if not (1 <= len(clean_q_text) <= 500):
        msg = urllib.parse.quote("Panjang teks soal harus antara 1 sampai 500 karakter.")
        return RedirectResponse(
            url=f"/lecturer/materi/{subchapter_id}?view=exam&segment_level={segment_level}&segment_ref_id={segment_ref_id}&error={msg}",
            status_code=302
        )

    parsed_opts = []
    if options_raw:
        parsed_opts = [opt.strip() for opt in options_raw.replace("\r\n", "\n").split("\n") if opt.strip()]

    if question_type == "pg" and len(parsed_opts) < 2:
        msg = urllib.parse.quote("Opsi jawaban pilihan ganda tidak boleh kosong dan harus memiliki minimal 2 opsi.")
        return RedirectResponse(
            url=f"/lecturer/materi/{subchapter_id}?view=exam&segment_level={segment_level}&segment_ref_id={segment_ref_id}&error={msg}",
            status_code=302
        )

    if question_type == "essay":
        clean_key = (answer_key or "").strip()
        if not (1 <= len(clean_key) <= 1000):
            msg = urllib.parse.quote("Panjang kunci jawaban esai harus antara 1 sampai 1000 karakter.")
            return RedirectResponse(
                url=f"/lecturer/materi/{subchapter_id}?view=exam&segment_level={segment_level}&segment_ref_id={segment_ref_id}&error={msg}",
                status_code=302
            )

    new_draft = {
        "draft_id": int(datetime.utcnow().timestamp()),
        "segment_level": segment_level,
        "segment_ref_id": segment_ref_id,
        "question_type": question_type,
        "question_text": clean_q_text,
        "options": parsed_opts,
        "correct_option": correct_option.strip() if correct_option else (parsed_opts[0][0] if parsed_opts else "A"),
        "answer_key": (answer_key or "").strip(),
        "status": "validated",
        "is_validated": True
    }

    drafts = load_staging_questions(module_id)
    drafts.append(new_draft)
    save_staging_questions(module_id, drafts)

    return RedirectResponse(
        url=f"/lecturer/materi/{subchapter_id}?view=exam&segment_level={segment_level}&segment_ref_id={segment_ref_id}",
        status_code=302
    )

# --- 4. STRUCTURE CRUD & TEXT EXTRACTION ---
@router.post("/modules/create")
async def create_module(
    perkuliahan_id: int = Form(...),
    title: str = Form(...),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(dosen_only)
):
    new_mod = Module(perkuliahan_id=perkuliahan_id, title=title)
    db.add(new_mod)
    await db.commit()
    return RedirectResponse(url=f"/lecturer/matakuliah/{perkuliahan_id}", status_code=302)

@router.post("/modules/upload-auto")
async def upload_auto_module(
    perkuliahan_id: int = Form(...),
    title: str = Form(...),
    file: UploadFile = File(...),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(dosen_only)
):
    """
    Upload file materi (Docx/PDF/TXT) lalu otomatis deteksi struktur
    Bab/Subbab menggunakan segmentation.py. Langsung membuat entitas
    Module → Chapter → Subchapter dengan content_text dari hasil segmentasi.
    """
    # Verifikasi Otorisasi Kepemilikan Perkuliahan (Anti-IDOR)
    p_stmt = select(Perkuliahan).where(Perkuliahan.id == perkuliahan_id)
    p = (await db.execute(p_stmt)).scalar_one_or_none()
    if not p or (p.lecturer_id != current_user.id and current_user.role != "admin"):
        raise HTTPException(status_code=403, detail="Anda tidak memiliki hak akses mengunggah materi pada perkuliahan ini.")

    if not file or not file.filename:
        msg = urllib.parse.quote("Berkas tidak valid.")
        return RedirectResponse(
            url=f"/lecturer/matakuliah/{perkuliahan_id}?error={msg}",
            status_code=302
        )

    raw_name = os.path.basename(file.filename)
    ext = os.path.splitext(raw_name)[1].lower()
    if ext not in [".pdf", ".docx"]:
        msg = urllib.parse.quote("Format berkas tidak didukung. Hanya berkas .pdf dan .docx yang diizinkan.")
        return RedirectResponse(
            url=f"/lecturer/matakuliah/{perkuliahan_id}?error={msg}",
            status_code=302
        )

    content = await file.read()
    if len(content) == 0:
        msg = urllib.parse.quote("Berkas materi kosong (0 byte).")
        return RedirectResponse(
            url=f"/lecturer/matakuliah/{perkuliahan_id}?error={msg}",
            status_code=302
        )

    if len(content) > 10 * 1024 * 1024:
        msg = urllib.parse.quote("Ukuran berkas melebihi batas maksimal 10 MB.")
        return RedirectResponse(
            url=f"/lecturer/matakuliah/{perkuliahan_id}?error={msg}",
            status_code=302
        )

    if ext == ".pdf":
        try:
            import fitz
            pdf_doc = fitz.open(stream=content, filetype="pdf")
            page_count = len(pdf_doc)
            pdf_doc.close()
            if page_count < 1 or page_count > 100:
                msg = urllib.parse.quote(f"Jumlah halaman berkas PDF harus antara 1 sampai 100 halaman (terdeteksi: {page_count} halaman).")
                return RedirectResponse(
                    url=f"/lecturer/matakuliah/{perkuliahan_id}?error={msg}",
                    status_code=302
                )
        except Exception as e_pdf:
            msg = urllib.parse.quote(f"Gagal memvalidasi berkas PDF: {e_pdf}")
            return RedirectResponse(
                url=f"/lecturer/matakuliah/{perkuliahan_id}?error={msg}",
                status_code=302
            )

    # Simpan file yang diupload dengan nama aman
    clean_base = re.sub(r'[^a-zA-Z0-9_-]', '_', os.path.splitext(raw_name)[0])[:50]
    safe_name = f"auto_{perkuliahan_id}_{int(time.time())}_{clean_base}{ext}"
    dest_path = os.path.join(UPLOAD_DIR, safe_name)
    with open(dest_path, "wb") as buffer:
        buffer.write(content)

    # Jalankan segmentasi otomatis (non-AI, metadata/regex based)
    try:
        segments = await asyncio.to_thread(extract_structure, dest_path)
    except ValueError as e:
        return RedirectResponse(
            url=f"/lecturer/matakuliah/{perkuliahan_id}?msg=Format+file+tidak+didukung",
            status_code=302
        )
    except Exception as e:
        return RedirectResponse(
            url=f"/lecturer/matakuliah/{perkuliahan_id}?msg=Gagal+memproses+file",
            status_code=302
        )

    structure = group_into_bab_subbab(segments)

    if not structure:
        # Jika segmentasi gagal mendeteksi struktur, fallback:
        # buat 1 Bab + 1 Subbab dengan seluruh teks
        full_text = extract_text_from_file(dest_path)
        structure = {
            "Bab 1": {
                "text": "",
                "subbab": [{"title": "Materi Utama", "text": full_text}]
            }
        }

    # Buat Module
    new_mod = Module(perkuliahan_id=perkuliahan_id, title=title, file_path=dest_path)
    db.add(new_mod)
    await db.flush()  # mendapat new_mod.id tanpa commit dulu

    # Buat Chapter & Subchapter dari hasil segmentasi
    chap_order = 0
    first_sub_id = None
    for bab_title, content in structure.items():
        chap_order += 1
        new_chap = Chapter(
            module_id=new_mod.id,
            title=bab_title,
            order_number=chap_order,
            content_text=content.get("text", "")
        )
        db.add(new_chap)
        await db.flush()

        subbab_list = content.get("subbab", [])
        if subbab_list:
            for sub_order, sub in enumerate(subbab_list, 1):
                new_sub = Subchapter(
                    chapter_id=new_chap.id,
                    order_number=sub_order,
                    title=sub["title"],
                    content_text=sub.get("text", "")
                )
                db.add(new_sub)
                await db.flush()
                if first_sub_id is None:
                    first_sub_id = new_sub.id
        else:
            # Bab tanpa subbab -> buat 1 subbab default dengan teks bab
            new_sub = Subchapter(
                chapter_id=new_chap.id,
                order_number=1,
                title=bab_title,
                content_text=content.get("text", "")
            )
            db.add(new_sub)
            await db.flush()
            if first_sub_id is None:
                first_sub_id = new_sub.id

    await db.commit()

    # Redirect ke halaman detail materi pertama yang baru dibuat
    if first_sub_id:
        return RedirectResponse(
            url=f"/lecturer/materi/{first_sub_id}",
            status_code=302
        )
    return RedirectResponse(url=f"/lecturer/matakuliah/{perkuliahan_id}", status_code=302)

@router.post("/modules/update")
async def update_module(
    module_id: int = Form(...),
    perkuliahan_id: int = Form(...),
    title: str = Form(...),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(dosen_only)
):
    mod_stmt = select(Module).where(Module.id == module_id)
    mod = (await db.execute(mod_stmt)).scalar_one_or_none()
    if mod:
        mod.title = title
        await db.commit()
    return RedirectResponse(url=f"/lecturer/matakuliah/{perkuliahan_id}", status_code=302)

@router.post("/chapters/create")
async def create_chapter(
    module_id: int = Form(...),
    perkuliahan_id: int = Form(...),
    title: str = Form(...),
    order_number: int = Form(1),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(dosen_only)
):
    new_chap = Chapter(module_id=module_id, title=title, order_number=order_number)
    db.add(new_chap)
    await db.commit()
    return RedirectResponse(url=f"/lecturer/matakuliah/{perkuliahan_id}", status_code=302)

@router.post("/subchapters/create")
async def create_subchapter(
    chapter_id: int = Form(...),
    perkuliahan_id: int = Form(...),
    title: str = Form(...),
    order_number: Optional[int] = Form(None),
    raw_text: Optional[str] = Form(None),
    file: Optional[UploadFile] = File(None),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(dosen_only)
):
    if order_number is None or order_number <= 0:
        count_stmt = select(func.count(Subchapter.id)).where(Subchapter.chapter_id == chapter_id)
        existing_count = (await db.execute(count_stmt)).scalar() or 0
        order_number = existing_count + 1

    extracted_text = ""
    file_path = None

    if file and file.filename:
        safe_name = f"sub_{chapter_id}_{order_number}_" + file.filename.replace(" ", "_")
        dest_path = os.path.join(UPLOAD_DIR, safe_name)
        with open(dest_path, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)
        file_path = dest_path
        # Extract text non-AI
        extracted_text = extract_text_from_file(dest_path)
    elif raw_text and raw_text.strip():
        extracted_text = clean_extracted_text(raw_text)

    new_sub = Subchapter(
        chapter_id=chapter_id,
        order_number=order_number,
        title=title,
        content_path=file_path,
        content_text=extracted_text
    )
    db.add(new_sub)
    await db.commit()
    return RedirectResponse(url=f"/lecturer/matakuliah/{perkuliahan_id}?active_sub_id={new_sub.id}", status_code=302)

@router.post("/chapters/update")
async def update_chapter(
    chapter_id: int = Form(...),
    redirect_sub_id: int = Form(...),
    title: str = Form(...),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(dosen_only)
):
    chap_stmt = select(Chapter).where(Chapter.id == chapter_id)
    chap = (await db.execute(chap_stmt)).scalar_one_or_none()
    if chap:
        chap.title = title
        await db.commit()

    return RedirectResponse(url=f"/lecturer/materi/{redirect_sub_id}", status_code=302)

@router.post("/subchapters/update")
async def update_subchapter(
    subchapter_id: int = Form(...),
    title: str = Form(...),
    raw_text: Optional[str] = Form(None),
    file: Optional[UploadFile] = File(None),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(dosen_only)
):
    sub_stmt = select(Subchapter).where(Subchapter.id == subchapter_id)
    sub = (await db.execute(sub_stmt)).scalar_one_or_none()
    if sub:
        sub.title = title
        if file and file.filename:
            safe_name = f"sub_{sub.chapter_id}_{sub.order_number}_" + file.filename.replace(" ", "_")
            dest_path = os.path.join(UPLOAD_DIR, safe_name)
            with open(dest_path, "wb") as buffer:
                shutil.copyfileobj(file.file, buffer)
            sub.content_path = dest_path
            sub.content_text = extract_text_from_file(dest_path)
        elif raw_text and raw_text.strip():
            sub.content_text = clean_extracted_text(raw_text)

        await db.commit()

    return RedirectResponse(url=f"/lecturer/materi/{subchapter_id}", status_code=302)

def cleanup_text_images(text: Optional[str]):
    """Membereskan file gambar fisik yang di-embed dalam content_text jika ada."""
    if not text:
        return
    img_srcs = set(re.findall(r'/storage/uploads/images/[^\s"\'<>]+', text))
    for img_src in img_srcs:
        clean_rel = img_src.lstrip("/").replace("/", os.sep)
        disk_img_path = os.path.join(".", clean_rel)
        if os.path.exists(disk_img_path):
            try:
                os.remove(disk_img_path)
            except Exception as e:
                print(f"[Cleanup Warning] Gagal menghapus gambar {disk_img_path}: {e}")

@router.post("/chapters/delete")
async def delete_chapter(
    chapter_id: int = Form(...),
    redirect_sub_id: int = Form(...),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(dosen_only)
):
    chap_stmt = select(Chapter).where(Chapter.id == chapter_id).options(selectinload(Chapter.subchapters))
    chap = (await db.execute(chap_stmt)).scalar_one_or_none()
    if chap:
        cleanup_text_images(chap.content_text)
        s_rows = (await db.execute(select(Subchapter.id).where(Subchapter.chapter_id == chapter_id))).scalars().all()
        subchapter_ids = list(set([sub.id for sub in chap.subchapters] + list(s_rows)))
        for sub in chap.subchapters:
            cleanup_text_images(sub.content_text)
            await db.delete(sub)

        # 1. Hapus jadwal Spaced Repetition (Schedule) mahasiswa terkait bab dan subbab ini (termasuk pretest)
        await db.execute(
            delete(Schedule).where(
                Schedule.segment_level == "chapter",
                Schedule.segment_ref_id == chapter_id
            )
        )
        if subchapter_ids:
            await db.execute(
                delete(Schedule).where(
                    Schedule.segment_level.in_(["subchapter", "pretest"]),
                    Schedule.segment_ref_id.in_(subchapter_ids)
                )
            )

        # 2. Hapus riwayat pengerjaan ujian / daily review (TestAttempt) terkait bab dan subbab ini
        await db.execute(
            delete(TestAttempt).where(
                TestAttempt.segment_level == "chapter",
                TestAttempt.segment_ref_id == chapter_id
            )
        )
        if subchapter_ids:
            await db.execute(
                delete(TestAttempt).where(
                    TestAttempt.segment_level.in_(["subchapter", "pretest"]),
                    TestAttempt.segment_ref_id.in_(subchapter_ids)
                )
            )

        # 3. Hapus refleksi (Reflection) terkait bab dan subbab ini
        await db.execute(
            delete(Reflection).where(
                Reflection.segment_level == "chapter",
                Reflection.segment_ref_id == chapter_id
            )
        )
        if subchapter_ids:
            await db.execute(
                delete(Reflection).where(
                    Reflection.segment_level.in_(["subchapter", "pretest"]),
                    Reflection.segment_ref_id.in_(subchapter_ids)
                )
            )

        # 4. Hapus penugasan (Tugas) terkait bab dan subbab ini
        await db.execute(
            delete(Tugas).where(
                Tugas.segment_level == "chapter",
                Tugas.segment_ref_id == chapter_id
            )
        )
        if subchapter_ids:
            await db.execute(
                delete(Tugas).where(
                    Tugas.segment_level == "subchapter",
                    Tugas.segment_ref_id.in_(subchapter_ids)
                )
            )

        await db.delete(chap)
        await db.commit()

    # Find another remaining subchapter to redirect if the deleted chapter contained current sub
    remain_sub = (await db.execute(select(Subchapter.id).limit(1))).scalar_one_or_none()
    target_id = redirect_sub_id if redirect_sub_id != 0 else (remain_sub or 1)
    return RedirectResponse(url=f"/lecturer/materi/{target_id}", status_code=302)

@router.post("/subchapters/delete")
async def delete_subchapter(
    subchapter_id: int = Form(...),
    redirect_sub_id: int = Form(...),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(dosen_only)
):
    sub_stmt = select(Subchapter).where(Subchapter.id == subchapter_id)
    sub = (await db.execute(sub_stmt)).scalar_one_or_none()
    if sub:
        cleanup_text_images(sub.content_text)

        # 1. Hapus jadwal Spaced Repetition (Schedule) mahasiswa terkait subbab ini (termasuk pretest)
        await db.execute(
            delete(Schedule).where(
                Schedule.segment_level.in_(["subchapter", "pretest"]),
                Schedule.segment_ref_id == subchapter_id
            )
        )

        # 2. Hapus riwayat pengerjaan ujian / daily review (TestAttempt) terkait subbab ini
        await db.execute(
            delete(TestAttempt).where(
                TestAttempt.segment_level.in_(["subchapter", "pretest"]),
                TestAttempt.segment_ref_id == subchapter_id
            )
        )

        # 3. Hapus refleksi (Reflection) terkait subbab ini
        await db.execute(
            delete(Reflection).where(
                Reflection.segment_level.in_(["subchapter", "pretest"]),
                Reflection.segment_ref_id == subchapter_id
            )
        )

        # 4. Hapus penugasan (Tugas) terkait subbab ini
        await db.execute(
            delete(Tugas).where(
                Tugas.segment_level == "subchapter",
                Tugas.segment_ref_id == subchapter_id
            )
        )

        await db.delete(sub)
        await db.commit()

    # Redirect to another subchapter if the current one was deleted
    remain_sub = (await db.execute(select(Subchapter.id).where(Subchapter.id != subchapter_id).limit(1))).scalar_one_or_none()
    target_id = redirect_sub_id if redirect_sub_id != subchapter_id else (remain_sub or 1)
    return RedirectResponse(url=f"/lecturer/materi/{target_id}", status_code=302)

@router.post("/chapters/{chapter_id}/finalize")
async def finalize_chapter(
    chapter_id: int,
    perkuliahan_id: int = Form(...),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(dosen_only)
):
    c_stmt = select(Chapter).where(Chapter.id == chapter_id).options(selectinload(Chapter.subchapters))
    chap = (await db.execute(c_stmt)).scalar_one_or_none()
    if chap:
        # Aggregate subchapter texts
        full_text = "\n\n".join([sub.content_text for sub in chap.subchapters if sub.content_text])
        chap.content_text = full_text
        chap.is_finalized = True
        await db.commit()
    return RedirectResponse(url=f"/lecturer/matakuliah/{perkuliahan_id}", status_code=302)

@router.post("/modules/{module_id}/finalize")
async def finalize_module(
    module_id: int,
    perkuliahan_id: int = Form(...),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(dosen_only)
):
    m_stmt = select(Module).where(Module.id == module_id).options(
        selectinload(Module.chapters).selectinload(Chapter.subchapters)
    )
    mod = (await db.execute(m_stmt)).scalar_one_or_none()
    if mod:
        # Aggregate chapter texts
        full_text = "\n\n".join([c.content_text for c in mod.chapters if c.content_text])
        mod.content_text = full_text
        mod.is_finalized = True
        await db.commit()
    return RedirectResponse(url=f"/lecturer/matakuliah/{perkuliahan_id}", status_code=302)

@router.post("/modules/{module_id}/toggle-status")
async def toggle_module_status(
    module_id: int,
    request: Request,
    perkuliahan_id: Optional[int] = Form(None),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(dosen_only)
):
    m_stmt = select(Module).where(Module.id == module_id).options(
        selectinload(Module.perkuliahan)
    )
    mod = (await db.execute(m_stmt)).scalar_one_or_none()
    if not mod:
        if "application/json" in request.headers.get("accept", "") or request.headers.get("x-requested-with") == "XMLHttpRequest":
            return JSONResponse({"status": "error", "message": "Modul tidak ditemukan."}, status_code=404)
        raise HTTPException(status_code=404, detail="Modul tidak ditemukan.")

    # Otorisasi dosen pengampu (anti-IDOR)
    if mod.perkuliahan and mod.perkuliahan.lecturer_id != current_user.id and current_user.role != "admin":
        if "application/json" in request.headers.get("accept", "") or request.headers.get("x-requested-with") == "XMLHttpRequest":
            return JSONResponse({"status": "error", "message": "Anda tidak memiliki akses ke modul ini."}, status_code=403)
        raise HTTPException(status_code=403, detail="Akses ditolak.")

    # Toggle status aktif/nonaktif
    mod.is_active = not bool(mod.is_active)
    await db.commit()
    await db.refresh(mod)

    # Respons JSON untuk AJAX fetch
    if "application/json" in request.headers.get("accept", "") or request.headers.get("x-requested-with") == "XMLHttpRequest":
        return JSONResponse({
            "status": "success",
            "module_id": mod.id,
            "is_active": mod.is_active,
            "message": f"Modul '{mod.title}' berhasil {'diaktifkan' if mod.is_active else 'dinonaktifkan'}."
        })

    target_pid = perkuliahan_id or (mod.perkuliahan_id if mod.perkuliahan_id else "")
    return RedirectResponse(url=f"/lecturer/matakuliah/{target_pid}?msg=status_updated", status_code=303)

@router.post("/modules/{module_id}/delete")
async def delete_module(
    module_id: int,
    perkuliahan_id: int = Form(...),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(dosen_only)
):
    m_stmt = select(Module).where(Module.id == module_id).options(
        selectinload(Module.chapters).selectinload(Chapter.subchapters)
    )
    mod = (await db.execute(m_stmt)).scalar_one_or_none()

    if mod:
        # 1. Hapus berkas fisik yang diupload (PDF, DOCX, TXT) jika ada
        if mod.file_path and os.path.exists(mod.file_path):
            try:
                os.remove(mod.file_path)
            except Exception as e:
                print(f"[Delete Module Warning] Gagal menghapus berkas materi {mod.file_path}: {e}")

        # 2. Hapus berkas gambar hasil ekstraksi yang terikat dengan modul/chapter/subchapter
        all_texts = []
        if mod.content_text:
            all_texts.append(mod.content_text)
        for chap in mod.chapters:
            if chap.content_text:
                all_texts.append(chap.content_text)
            for sub in chap.subchapters:
                if sub.content_text:
                    all_texts.append(sub.content_text)

        combined_text = "\n".join(all_texts)
        cleanup_text_images(combined_text)

        # 3. Hapus berkas staging soal draft jika ada
        staging_file = os.path.join("storage", "staging", "questions", f"module_{module_id}_draft.json")
        if os.path.exists(staging_file):
            try:
                os.remove(staging_file)
            except Exception:
                pass

        # 4. Ambil seluruh ID bab dan subbab yang terkait dengan modul ini secara komprehensif
        c_rows = (await db.execute(select(Chapter.id).where(Chapter.module_id == module_id))).scalars().all()
        chapter_ids = list(set([c.id for c in mod.chapters] + list(c_rows)))
        
        subchapter_ids = [s.id for c in mod.chapters for s in c.subchapters]
        if chapter_ids:
            s_rows = (await db.execute(select(Subchapter.id).where(Subchapter.chapter_id.in_(chapter_ids)))).scalars().all()
            subchapter_ids = list(set(subchapter_ids + list(s_rows)))

        # 5. Hapus seluruh jadwal Spaced Repetition (Schedule) mahasiswa yang terkait dengan modul, bab, dan subbab ini (termasuk pretest)
        await db.execute(
            delete(Schedule).where(
                Schedule.segment_level == "module",
                Schedule.segment_ref_id == module_id
            )
        )
        if chapter_ids:
            await db.execute(
                delete(Schedule).where(
                    Schedule.segment_level == "chapter",
                    Schedule.segment_ref_id.in_(chapter_ids)
                )
            )
        if subchapter_ids:
            await db.execute(
                delete(Schedule).where(
                    Schedule.segment_level.in_(["subchapter", "pretest"]),
                    Schedule.segment_ref_id.in_(subchapter_ids)
                )
            )

        # 6. Hapus seluruh riwayat pengerjaan ujian / daily review (TestAttempt) terkait modul, bab, dan subbab ini
        await db.execute(
            delete(TestAttempt).where(
                TestAttempt.segment_level == "module",
                TestAttempt.segment_ref_id == module_id
            )
        )
        if chapter_ids:
            await db.execute(
                delete(TestAttempt).where(
                    TestAttempt.segment_level == "chapter",
                    TestAttempt.segment_ref_id.in_(chapter_ids)
                )
            )
        if subchapter_ids:
            await db.execute(
                delete(TestAttempt).where(
                    TestAttempt.segment_level.in_(["subchapter", "pretest"]),
                    TestAttempt.segment_ref_id.in_(subchapter_ids)
                )
            )

        # 7. Hapus seluruh refleksi pemahaman mahasiswa (Reflection) terkait modul, bab, dan subbab ini
        await db.execute(
            delete(Reflection).where(
                Reflection.segment_level == "module",
                Reflection.segment_ref_id == module_id
            )
        )
        if chapter_ids:
            await db.execute(
                delete(Reflection).where(
                    Reflection.segment_level == "chapter",
                    Reflection.segment_ref_id.in_(chapter_ids)
                )
            )
        if subchapter_ids:
            await db.execute(
                delete(Reflection).where(
                    Reflection.segment_level.in_(["subchapter", "pretest"]),
                    Reflection.segment_ref_id.in_(subchapter_ids)
                )
            )

        # 8. Hapus penugasan (Tugas) terkait segmen modul, bab, dan subbab ini
        await db.execute(
            delete(Tugas).where(
                Tugas.segment_level == "module",
                Tugas.segment_ref_id == module_id
            )
        )
        if chapter_ids:
            await db.execute(
                delete(Tugas).where(
                    Tugas.segment_level == "chapter",
                    Tugas.segment_ref_id.in_(chapter_ids)
                )
            )
        if subchapter_ids:
            await db.execute(
                delete(Tugas).where(
                    Tugas.segment_level == "subchapter",
                    Tugas.segment_ref_id.in_(subchapter_ids)
                )
            )

        # 9. Hapus entitas modul dari database (cascade ke chapters, subchapters, questions)
        await db.delete(mod)
        await db.commit()

    return RedirectResponse(url=f"/lecturer/matakuliah/{perkuliahan_id}", status_code=302)

# --- 5. AI QUESTION GENERATION & STAGING VALIDATION ---
@router.post("/questions/generate")
async def trigger_generate_questions(
    perkuliahan_id: Optional[str] = Form(None),
    module_id: Optional[str] = Form(None),
    segment_level: Optional[str] = Form("subchapter"),
    segment_ref_id: Optional[str] = Form(None),
    subchapter_id: Optional[str] = Form(None),
    pg_count: Optional[str] = Form(None),
    essay_count: Optional[str] = Form(None),
    duration_minutes: Optional[str] = Form(None),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(dosen_only)
):
    try:
        def _parse_safe_int(val, default_val=None):
            if val is None:
                return default_val
            val_str = str(val).strip()
            if val_str == "" or val_str.lower() == "none" or val_str.lower() == "null":
                return default_val
            try:
                return int(val_str)
            except (ValueError, TypeError):
                return default_val

        p_id = _parse_safe_int(perkuliahan_id)
        m_id = _parse_safe_int(module_id)
        s_id = _parse_safe_int(subchapter_id)
        ref_id = _parse_safe_int(segment_ref_id) or s_id

        seg_lvl = str(segment_level or "subchapter").strip().lower()
        if seg_lvl not in ["subchapter", "chapter", "module"]:
            seg_lvl = "subchapter"

        # Resolusi otomatis entity jika ada parameter yang kosong
        target_sub = None
        if s_id or (seg_lvl == "subchapter" and ref_id):
            sub_lookup_id = s_id or ref_id
            target_sub = (await db.execute(select(Subchapter).options(
                selectinload(Subchapter.chapter).selectinload(Chapter.module).selectinload(Module.perkuliahan)
            ).where(Subchapter.id == sub_lookup_id))).scalar_one_or_none()

        if target_sub:
            if not ref_id and seg_lvl == "subchapter":
                ref_id = target_sub.id
            if not s_id:
                s_id = target_sub.id
            if not m_id and target_sub.chapter and target_sub.chapter.module:
                m_id = target_sub.chapter.module.id
            if not p_id and target_sub.chapter and target_sub.chapter.module and target_sub.chapter.module.perkuliahan:
                p_id = target_sub.chapter.module.perkuliahan.id

        # Parsing target kuota soal
        default_pg = 10 if seg_lvl == "module" else 4
        default_essay = 5 if seg_lvl == "module" else 1

        target_pg = _parse_safe_int(pg_count, default_pg)
        target_essay = _parse_safe_int(essay_count, default_essay)
        if target_pg is None: target_pg = default_pg
        if target_essay is None: target_essay = default_essay
        target_pg = max(0, target_pg)
        target_essay = max(0, target_essay)

        total_q = target_pg + target_essay
        sub_id_to_redirect = s_id or ref_id or 1

        # BVA D03 Check: Jumlah Soal (JS: 1 s.d. 20)
        if not (1 <= total_q <= 20):
            msg = urllib.parse.quote("Jumlah butir soal yang digenerate harus antara 1 sampai 20 butir.")
            return RedirectResponse(
                url=f"/lecturer/materi/{sub_id_to_redirect}?view=exam&segment_level={seg_lvl}&segment_ref_id={ref_id}&error={msg}",
                status_code=302
            )

        logger.info(f"[AI Question Gen] Permintaan: pg={pg_count}, essay={essay_count} -> Target: {target_pg} PG & {target_essay} Esai for {seg_lvl} (ref_id={ref_id}, module_id={m_id})")

        content_text = ""
        if seg_lvl == "subchapter":
            sub_stmt = select(Subchapter).options(
                selectinload(Subchapter.chapter).selectinload(Chapter.module).selectinload(Module.perkuliahan).selectinload(Perkuliahan.mata_kuliah)
            ).where(Subchapter.id == ref_id)
            sub = (await db.execute(sub_stmt)).scalar_one_or_none()
            if sub:
                content_text = (sub.content_text or "").strip()
                if not content_text and sub.content_path and os.path.exists(sub.content_path):
                    try:
                        ext_text = extract_text_from_file(sub.content_path)
                        content_text = clean_extracted_text(ext_text)
                    except Exception as e_file:
                        logger.warning(f"Gagal extract dari sub.content_path: {e_file}")
                sub_id_to_redirect = sub.id
        elif seg_lvl == "chapter":
            chap_stmt = select(Chapter).options(
                selectinload(Chapter.subchapters),
                selectinload(Chapter.module).selectinload(Module.perkuliahan).selectinload(Perkuliahan.mata_kuliah)
            ).where(Chapter.id == ref_id)
            chap = (await db.execute(chap_stmt)).scalar_one_or_none()
            if chap:
                sub_texts = []
                for s in (chap.subchapters or []):
                    if s.content_text and s.content_text.strip():
                        sub_texts.append(f"### Subbab {s.order_number}: {s.title}\n{s.content_text.strip()}")
                
                combined_subs = "\n\n".join(sub_texts)
                if combined_subs:
                    content_text = f"# BAB {chap.order_number}: {chap.title}\n\n{combined_subs}"
                else:
                    content_text = (chap.content_text or "").strip()
                
                if chap.subchapters:
                    sub_id_to_redirect = chap.subchapters[0].id
        else: # module
            mod_stmt = select(Module).options(
                selectinload(Module.chapters).selectinload(Chapter.subchapters),
                selectinload(Module.perkuliahan).selectinload(Perkuliahan.mata_kuliah)
            ).where(Module.id == ref_id)
            mod = (await db.execute(mod_stmt)).scalar_one_or_none()
            if mod:
                all_chap_texts = []
                for c in (mod.chapters or []):
                    sub_texts = []
                    for s in (c.subchapters or []):
                        if s.content_text and s.content_text.strip():
                            sub_texts.append(f"Subbab {s.order_number}: {s.title}\n{s.content_text.strip()}")
                    if sub_texts:
                        all_chap_texts.append(f"## BAB {c.order_number}: {c.title}\n" + "\n\n".join(sub_texts))
                    elif c.content_text and c.content_text.strip():
                        all_chap_texts.append(f"## BAB {c.order_number}: {c.title}\n{c.content_text.strip()}")
                
                if all_chap_texts:
                    content_text = f"# MODUL: {mod.title}\n\n" + "\n\n".join(all_chap_texts)
                else:
                    content_text = (mod.content_text or "").strip()

                for c in (mod.chapters or []):
                    if c.subchapters:
                        sub_id_to_redirect = c.subchapters[0].id
                        break

        # BVA D03 Check: Panjang Teks Materi (PT: 1 s.d. 10.000 karakter)
        clean_text_len = len(content_text.strip())
        if not (1 <= clean_text_len <= 10000):
            msg = urllib.parse.quote(f"Panjang teks materi untuk pembuatan soal harus antara 1 sampai 10.000 karakter (terdeteksi: {clean_text_len} karakter).")
            return RedirectResponse(
                url=f"/lecturer/materi/{sub_id_to_redirect}?view=exam&segment_level={seg_lvl}&segment_ref_id={ref_id}&error={msg}",
                status_code=302
            )

        # Hapus langsung soal lama di database untuk segmen ini agar bersih dan langsung digantikan secara total
        if seg_lvl == "subchapter" and ref_id:
            await db.execute(delete(Question).where(Question.subchapter_id == ref_id))
        elif seg_lvl == "chapter" and ref_id:
            await db.execute(delete(Question).where(Question.chapter_id == ref_id))
        elif seg_lvl == "module" and ref_id:
            await db.execute(delete(Question).where(Question.module_id == ref_id))

        # Parsing target durasi pengerjaan kuis (5 - 120 menit / hingga 2 jam)
        default_dur = 60 if seg_lvl == "module" else (30 if seg_lvl == "chapter" else 15)
        parsed_duration = _parse_safe_int(duration_minutes, default_dur)
        if parsed_duration is None or parsed_duration < 5:
            parsed_duration = default_dur
        parsed_duration = min(120, max(5, parsed_duration))

        # Simpan durasi pengerjaan ke database
        if seg_lvl == "subchapter" and ref_id:
            await db.execute(update(Subchapter).where(Subchapter.id == ref_id).values(quiz_duration_minutes=parsed_duration))
        elif seg_lvl == "chapter" and ref_id:
            await db.execute(update(Chapter).where(Chapter.id == ref_id).values(quiz_duration_minutes=parsed_duration))
        elif seg_lvl == "module" and ref_id:
            await db.execute(update(Module).where(Module.id == ref_id).values(quiz_duration_minutes=parsed_duration))

        await db.commit()

        # Generate questions via Multi-AI Cascade / Local NLP with custom quota and save to staging JSON
        effective_mod_id = m_id or 1
        await asyncio.to_thread(
            generate_questions_indobert,
            content_text,
            seg_lvl,
            ref_id or 1,
            effective_mod_id,
            target_pg,
            target_essay
        )

        # Redirect directly to content area with exam view and success indicator query param
        target_url = f"/lecturer/materi/{sub_id_to_redirect}?view=exam&segment_level={seg_lvl}&segment_ref_id={ref_id}&gen_msg=success"
        return RedirectResponse(url=target_url, status_code=302)
    except Exception as exc:
        logger.error(f"[AI Question Gen Error] {exc}", exc_info=True)
        fallback_sub = _parse_safe_int(subchapter_id) or _parse_safe_int(segment_ref_id) or 1
        return RedirectResponse(url=f"/lecturer/materi/{fallback_sub}?view=exam&error=Terjadi+kesalahan+saat+generate+soal", status_code=302)

@router.post("/exam/update_duration")
async def update_exam_duration(
    subchapter_id: int = Form(...),
    segment_level: str = Form(...),
    segment_ref_id: int = Form(...),
    duration_minutes: int = Form(...),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(dosen_only)
):
    dur = max(5, min(120, duration_minutes))
    seg_lvl = segment_level.strip().lower()
    if seg_lvl == "subchapter":
        await db.execute(update(Subchapter).where(Subchapter.id == segment_ref_id).values(quiz_duration_minutes=dur))
    elif seg_lvl == "chapter":
        await db.execute(update(Chapter).where(Chapter.id == segment_ref_id).values(quiz_duration_minutes=dur))
    elif seg_lvl == "module":
        await db.execute(update(Module).where(Module.id == segment_ref_id).values(quiz_duration_minutes=dur))
    await db.commit()

    return RedirectResponse(
        url=f"/lecturer/materi/{subchapter_id}?view=exam&segment_level={seg_lvl}&segment_ref_id={segment_ref_id}&msg=Durasi+waktu+kuis+berhasil+diatur+menjadi+{dur}+menit",
        status_code=302
    )

@router.get("/soal-staging/{perkuliahan_id}")
async def view_perkuliahan_staging_questions(
    perkuliahan_id: int,
    request: Request,
    current_user: User = Depends(dosen_only),
    db: AsyncSession = Depends(get_db)
):
    p_stmt = select(Perkuliahan).where(Perkuliahan.id == perkuliahan_id).options(
        selectinload(Perkuliahan.modules).selectinload(Module.chapters).selectinload(Chapter.subchapters)
    )
    p = (await db.execute(p_stmt)).scalar_one_or_none()
    if not p:
        return RedirectResponse(url="/lecturer/dashboard", status_code=302)

    # Check for staging questions in modules
    staging_questions = []
    if p.modules:
        for m in p.modules:
            m_drafts = load_staging_questions(m.id)
            if m_drafts:
                staging_questions.extend(m_drafts)

    if staging_questions:
        first_q = staging_questions[0]
        segment_level = first_q.get("segment_level", "subchapter")
        segment_ref_id = first_q.get("segment_ref_id")
        
        sub_id = None
        if segment_level == "subchapter":
            sub_id = segment_ref_id
        elif segment_level == "chapter":
            sub_item = (await db.execute(select(Subchapter.id).where(Subchapter.chapter_id == segment_ref_id).limit(1))).scalar_one_or_none()
            if sub_item:
                sub_id = sub_item
        elif segment_level == "module":
            sub_item = (await db.execute(select(Subchapter.id).join(Chapter).where(Chapter.module_id == segment_ref_id).limit(1))).scalar_one_or_none()
            if sub_item:
                sub_id = sub_item

        # Fallback if specific sub_id wasn't resolved
        if not sub_id:
            for m in p.modules:
                for c in m.chapters:
                    if c.subchapters:
                        sub_id = c.subchapters[0].id
                        break
                if sub_id:
                    break

        if sub_id:
            return RedirectResponse(
                url=f"/lecturer/materi/{sub_id}?view=exam&segment_level={segment_level}&segment_ref_id={segment_ref_id}",
                status_code=302
            )

    # Fallback to first available subchapter in perkuliahan to open exam view
    fallback_sub_id = None
    if p.modules:
        for m in p.modules:
            for c in m.chapters:
                if c.subchapters:
                    fallback_sub_id = c.subchapters[0].id
                    break
            if fallback_sub_id:
                break

    if fallback_sub_id:
        return RedirectResponse(url=f"/lecturer/materi/{fallback_sub_id}?view=exam", status_code=302)

    return RedirectResponse(url=f"/lecturer/matakuliah/{perkuliahan_id}", status_code=302)

@router.get("/questions/staging/{module_id}")
async def view_staging_questions(
    module_id: int,
    perkuliahan_id: int,
    request: Request,
    current_user: User = Depends(dosen_only),
    db: AsyncSession = Depends(get_db)
):
    staging_questions = load_staging_questions(module_id)
    if staging_questions:
        first_q = staging_questions[0]
        segment_level = first_q.get("segment_level", "subchapter")
        segment_ref_id = first_q.get("segment_ref_id")

        sub_id = None
        if segment_level == "subchapter":
            sub_id = segment_ref_id
        elif segment_level == "chapter":
            sub_item = (await db.execute(select(Subchapter.id).where(Subchapter.chapter_id == segment_ref_id).limit(1))).scalar_one_or_none()
            if sub_item:
                sub_id = sub_item
        elif segment_level == "module":
            sub_item = (await db.execute(select(Subchapter.id).join(Chapter).where(Chapter.module_id == segment_ref_id).limit(1))).scalar_one_or_none()
            if sub_item:
                sub_id = sub_item

        if sub_id:
            return RedirectResponse(
                url=f"/lecturer/materi/{sub_id}?view=exam&segment_level={segment_level}&segment_ref_id={segment_ref_id}",
                status_code=302
            )

    sub_item = (await db.execute(select(Subchapter.id).join(Chapter).where(Chapter.module_id == module_id).limit(1))).scalar_one_or_none()
    if sub_item:
        return RedirectResponse(url=f"/lecturer/materi/{sub_item}?view=exam", status_code=302)

    return RedirectResponse(url=f"/lecturer/matakuliah/{perkuliahan_id}", status_code=302)

@router.post("/questions/staging/{module_id}/commit")
async def commit_staging_questions(
    module_id: int,
    perkuliahan_id: int = Form(...),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(dosen_only)
):
    drafts = []
    module_ids = []
    if module_id == 0:
        p_stmt = select(Perkuliahan).where(Perkuliahan.id == perkuliahan_id).options(
            selectinload(Perkuliahan.modules)
        )
        p = (await db.execute(p_stmt)).scalar_one_or_none()
        if p and p.modules:
            for m in p.modules:
                module_ids.append(m.id)
                drafts.extend(load_staging_questions(m.id))
    else:
        module_ids.append(module_id)
        drafts = load_staging_questions(module_id)

    if not drafts:
        return RedirectResponse(url=f"/lecturer/matakuliah/{perkuliahan_id}", status_code=302)

    # Bersihkan soal lama di database untuk segmen yang sedang di-commit agar tidak terjadi duplikasi saat re-generate
    cleared_segments = set()
    for q in drafts:
        if q.get("status") != "rejected":
            s_level = q.get("segment_level", "subchapter")
            s_ref = q.get("segment_ref_id")
            seg_key = f"{s_level}_{s_ref}"
            if seg_key not in cleared_segments:
                if s_level == "subchapter" and s_ref:
                    await db.execute(delete(Question).where(Question.subchapter_id == s_ref))
                elif s_level == "chapter" and s_ref:
                    await db.execute(delete(Question).where(Question.chapter_id == s_ref))
                elif s_level == "module" and s_ref:
                    await db.execute(delete(Question).where(Question.module_id == s_ref))
                cleared_segments.add(seg_key)

    for q in drafts:
        if q.get("status") != "rejected":
            options_json = json.dumps(q.get("options")) if q.get("options") else None
            
            embedding_json = None
            if q.get("question_type") == "essay" and q.get("answer_key"):
                vec = compute_text_embedding(q.get("answer_key"))
                embedding_json = json.dumps(vec)

            sub_id = q.get("segment_ref_id") if q.get("segment_level") == "subchapter" else None
            chap_id = q.get("segment_ref_id") if q.get("segment_level") == "chapter" else None
            mod_id = q.get("segment_ref_id") if q.get("segment_level") == "module" else (module_id if module_id != 0 else (module_ids[0] if module_ids else None))

            new_q = Question(
                segment_level=q.get("segment_level", "subchapter"),
                subchapter_id=sub_id,
                chapter_id=chap_id,
                module_id=mod_id,
                question_type=q.get("question_type", "pg"),
                question_text=q.get("question_text", ""),
                options=options_json,
                correct_option=q.get("correct_option"),
                answer_key=q.get("answer_key"),
                answer_embedding=embedding_json,
                is_validated=True
            )
            db.add(new_q)
    
    await db.commit()

    # Clear committed staging file
    for mid in module_ids:
        staging_file = os.path.join("storage", "staging", "questions", f"module_{mid}_draft.json")
        if os.path.exists(staging_file):
            try: os.remove(staging_file)
            except Exception: pass

    return RedirectResponse(url=f"/lecturer/matakuliah/{perkuliahan_id}", status_code=302)

# --- 6. TUGAS & PENILAIAN MANUAL ---
@router.get("/tugas", response_class=HTMLResponse)
async def lecturer_tugas_list(
    request: Request,
    mk_id: Optional[int] = None,
    tab: str = "aktif",
    current_user: User = Depends(dosen_only),
    db: AsyncSession = Depends(get_db)
):
    p_stmt = select(Perkuliahan).where(Perkuliahan.lecturer_id == current_user.id).options(
        selectinload(Perkuliahan.mata_kuliah),
        selectinload(Perkuliahan.kelas),
        selectinload(Perkuliahan.modules).selectinload(Module.chapters).selectinload(Chapter.subchapters),
        selectinload(Perkuliahan.tugas_list).selectinload(Tugas.pengumpulan_list).selectinload(PengumpulanTugas.mahasiswa)
    )
    if mk_id:
        p_stmt = p_stmt.where(Perkuliahan.mata_kuliah_id == mk_id)

    perkuliahan_list = (await db.execute(p_stmt)).scalars().all()

    # Get distinct list of courses taught by this lecturer
    all_p_stmt = select(Perkuliahan).where(Perkuliahan.lecturer_id == current_user.id).options(selectinload(Perkuliahan.mata_kuliah))
    all_perkuliahans = (await db.execute(all_p_stmt)).scalars().all()
    courses = list({p.mata_kuliah for p in all_perkuliahans if p.mata_kuliah})

    now = datetime.utcnow()
    active_tugas = []
    past_tugas = []

    for p in perkuliahan_list:
        for t in p.tugas_list:
            if t.deadline >= now:
                active_tugas.append((p, t))
            else:
                past_tugas.append((p, t))

    return templates.TemplateResponse("lecturer/tugas.html", {
        "request": request,
        "current_user": current_user,
        "active_menu": "tugas",
        "perkuliahan_list": perkuliahan_list,
        "courses": courses,
        "selected_mk_id": mk_id,
        "active_tab": tab if tab in ["aktif", "selesai"] else "aktif",
        "active_tugas": active_tugas,
        "past_tugas": past_tugas
    })

@router.post("/tugas/create")
async def create_tugas(
    perkuliahan_id: int = Form(...),
    judul: str = Form(...),
    deskripsi: str = Form(...),
    deadline_str: str = Form(...),
    segment_level: Optional[str] = Form(None),
    segment_ref_id: Optional[int] = Form(None),
    is_in_class: Optional[bool] = Form(None),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(dosen_only)
):
    try:
        deadline = to_utc_datetime(datetime.fromisoformat(deadline_str))
    except Exception:
        deadline = datetime.utcnow()

    # Deteksi otomatis tugas sesi kelas dari jadwal perkuliahan
    p_stmt = select(Perkuliahan).where(Perkuliahan.id == perkuliahan_id)
    p = (await db.execute(p_stmt)).scalar_one_or_none()
    
    in_class_now = False
    if p:
        in_class_now = is_within_schedule(p.hari, p.jam_mulai, p.jam_selesai)
    
    final_is_in_class = is_in_class if is_in_class is not None else in_class_now

    new_t = Tugas(
        perkuliahan_id=perkuliahan_id,
        judul=judul.strip(),
        deskripsi=deskripsi.strip(),
        segment_level=segment_level,
        segment_ref_id=segment_ref_id,
        deadline=deadline,
        is_in_class=final_is_in_class
    )
    db.add(new_t)
    await db.commit()
    return RedirectResponse(url="/lecturer/tugas?msg=Tugas+berhasil+ditambahkan&tugas_sync=1", status_code=302)

@router.post("/tugas/{tugas_id}/edit")
async def edit_tugas(
    tugas_id: int,
    judul: str = Form(...),
    deskripsi: str = Form(...),
    deadline_str: str = Form(...),
    segment_level: Optional[str] = Form(None),
    segment_ref_id: Optional[int] = Form(None),
    is_in_class: Optional[bool] = Form(None),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(dosen_only)
):
    try:
        stmt = select(Tugas).where(Tugas.id == tugas_id)
        t = (await db.execute(stmt)).scalar_one_or_none()
        if t:
            t.judul = judul.strip()
            t.deskripsi = deskripsi.strip()
            t.deadline = to_utc_datetime(datetime.fromisoformat(deadline_str))
            if segment_level:
                t.segment_level = segment_level
            if segment_ref_id:
                t.segment_ref_id = segment_ref_id
            if is_in_class is not None:
                t.is_in_class = is_in_class
            await db.commit()
    except Exception as e:
        await db.rollback()
    return RedirectResponse(url="/lecturer/tugas?msg=Tugas+berhasil+diperbarui&tugas_sync=1", status_code=302)

@router.post("/tugas/{tugas_id}/delete")
async def delete_tugas(
    tugas_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(dosen_only)
):
    stmt = select(Tugas).where(Tugas.id == tugas_id)
    t = (await db.execute(stmt)).scalar_one_or_none()
    if t:
        await db.delete(t)
        await db.commit()
    return RedirectResponse(url="/lecturer/tugas?msg=Tugas+berhasil+dihapus", status_code=302)

@router.post("/tugas/grade")
async def grade_tugas_submission(
    submission_id: int = Form(...),
    nilai: float = Form(...),
    feedback: str = Form(""),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(dosen_only)
):
    await db.execute(
        update(PengumpulanTugas)
        .where(PengumpulanTugas.id == submission_id)
        .values(nilai=nilai, feedback=feedback)
    )
    await db.commit()
    return RedirectResponse(url="/lecturer/tugas?msg=Nilai+berhasil+disimpan", status_code=302)
