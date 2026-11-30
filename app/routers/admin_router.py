import os
import time
import csv
import io
import re
import logging
import urllib.parse
from typing import Optional, List
from fastapi import APIRouter, Depends, Request, Form, HTTPException, status, UploadFile, File
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy import select, func, delete
from sqlalchemy.orm import selectinload
from sqlalchemy.ext.asyncio import AsyncSession

logger = logging.getLogger(__name__)

from app.database import get_db
from app.models import User, Kelas, MahasiswaKelas, MataKuliah, Perkuliahan, Module, Chapter, Subchapter, TestAttempt, Schedule, Reflection
from app.auth import require_role, get_password_hash, get_current_active_user
from app.timezone import register_timezone_filters, to_local_datetime, format_datetime, format_date

router = APIRouter(prefix="/admin", tags=["Admin Master Data"])
templates = Jinja2Templates(directory="app/templates")
register_timezone_filters(templates)

# Admin role dependency
admin_only = require_role(["admin"])

@router.get("/dashboard", response_class=HTMLResponse)
async def admin_dashboard(
    request: Request,
    current_user: User = Depends(admin_only),
    db: AsyncSession = Depends(get_db)
):
    dosen_count = (await db.execute(select(func.count(User.id)).where(User.role == "dosen"))).scalar() or 0
    mhs_count = (await db.execute(select(func.count(User.id)).where(User.role == "mahasiswa"))).scalar() or 0
    kelas_count = (await db.execute(select(func.count(Kelas.id)))).scalar() or 0
    mk_count = (await db.execute(select(func.count(MataKuliah.id)))).scalar() or 0
    perkuliahan_count = (await db.execute(select(func.count(Perkuliahan.id)))).scalar() or 0

    return templates.TemplateResponse("admin/dashboard.html", {
        "request": request,
        "current_user": current_user,
        "active_menu": "dashboard",
        "counts": {
            "dosen": dosen_count,
            "mahasiswa": mhs_count,
            "kelas": kelas_count,
            "mk": mk_count,
            "perkuliahan": perkuliahan_count
        }
    })

# --- CRUD DOSEN ---
@router.get("/dosen", response_class=HTMLResponse)
async def list_dosen(
    request: Request,
    current_user: User = Depends(admin_only),
    db: AsyncSession = Depends(get_db)
):
    stmt = select(User).where(User.role == "dosen").order_by(User.full_name)
    dosen_list = (await db.execute(stmt)).scalars().all()
    return templates.TemplateResponse("admin/dosen.html", {
        "request": request,
        "current_user": current_user,
        "active_menu": "dosen",
        "dosen_list": dosen_list
    })

@router.get("/dosen/create")
async def get_create_dosen_fallback():
    return RedirectResponse(url="/admin/users?tab=dosen", status_code=302)

@router.post("/dosen/create")
async def create_dosen(
    nidn: str = Form(...),
    username: str = Form(...),
    full_name: str = Form(...),
    password: str = Form(...),
    redirect_to: Optional[str] = Form(None),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(admin_only)
):
    clean_nidn = nidn.strip()
    clean_name = full_name.strip()
    clean_uname = username.strip()
    clean_pwd = password.strip()

    target_base = redirect_to if redirect_to else "/admin/dosen"
    sep = "&" if "?" in target_base else "?"

    if not (1 <= len(clean_nidn) <= 50):
        msg = urllib.parse.quote("Panjang NIDN harus antara 1 sampai 50 karakter.")
        return RedirectResponse(url=f"{target_base}{sep}error={msg}", status_code=302)

    if not (1 <= len(clean_name) <= 150):
        msg = urllib.parse.quote("Panjang nama lengkap harus antara 1 sampai 150 karakter.")
        return RedirectResponse(url=f"{target_base}{sep}error={msg}", status_code=302)

    if not (1 <= len(clean_uname) <= 100):
        msg = urllib.parse.quote("Panjang username harus antara 1 sampai 100 karakter.")
        return RedirectResponse(url=f"{target_base}{sep}error={msg}", status_code=302)

    if not (8 <= len(clean_pwd) <= 255):
        msg = urllib.parse.quote("Panjang password harus antara 8 sampai 255 karakter.")
        return RedirectResponse(url=f"{target_base}{sep}error={msg}", status_code=302)

    # 1. Cek apakah NIDN/ID sudah ada di database
    stmt_check_id = select(User).where(func.lower(func.trim(User.id)) == func.lower(clean_nidn))
    existing_id = (await db.execute(stmt_check_id)).scalars().first()
    if existing_id:
        msg = urllib.parse.quote(f"NIDN/ID '{clean_nidn}' sudah terdaftar pada akun: {existing_id.full_name} (Role: {existing_id.role.capitalize()}). Gunakan NIDN/ID lain.")
        target_base = redirect_to if redirect_to else "/admin/dosen"
        sep = "&" if "?" in target_base else "?"
        return RedirectResponse(url=f"{target_base}{sep}error={msg}", status_code=302)

    # 2. Cek apakah Username login sudah digunakan
    stmt_check_uname = select(User).where(func.lower(func.trim(User.username)) == func.lower(clean_uname))
    existing_uname = (await db.execute(stmt_check_uname)).scalars().first()
    if existing_uname:
        msg = urllib.parse.quote(f"Username login '{clean_uname}' sudah digunakan oleh pengguna: {existing_uname.full_name} (ID: {existing_uname.id}). Silakan gunakan username login yang berbeda.")
        target_base = redirect_to if redirect_to else "/admin/dosen"
        sep = "&" if "?" in target_base else "?"
        return RedirectResponse(url=f"{target_base}{sep}error={msg}", status_code=302)

    hashed_pwd = get_password_hash(password.strip())
    new_user = User(
        id=clean_nidn,
        username=clean_uname,
        full_name=full_name.strip(),
        password=hashed_pwd,
        role="dosen"
    )
    db.add(new_user)
    try:
        await db.commit()
    except Exception as e:
        await db.rollback()
        msg = "Gagal+menambah+dosen.+ID+atau+Username+mungkin+sudah+ada."
        target_base = redirect_to if redirect_to else "/admin/dosen"
        sep = "&" if "?" in target_base else "?"
        return RedirectResponse(url=f"{target_base}{sep}error={msg}", status_code=302)

    target_base = redirect_to if redirect_to else "/admin/dosen"
    sep = "&" if "?" in target_base else "?"
    return RedirectResponse(url=f"{target_base}{sep}msg=Data+dosen+berhasil+ditambahkan", status_code=302)

@router.get("/dosen/{user_id}/update")
async def get_update_dosen_fallback(user_id: str):
    return RedirectResponse(url="/admin/dosen", status_code=302)

@router.post("/dosen/{user_id}/update")
async def update_dosen(
    user_id: str,
    full_name: str = Form(...),
    username: str = Form(...),
    password: Optional[str] = Form(None),
    redirect_to: Optional[str] = Form(None),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(admin_only)
):
    clean_id = user_id.strip()
    clean_uname = username.strip()

    stmt = select(User).where(func.lower(func.trim(User.id)) == func.lower(clean_id))
    dosen = (await db.execute(stmt)).scalars().first()
    if not dosen:
        stmt_u = select(User).where(func.lower(func.trim(User.username)) == func.lower(clean_uname))
        dosen = (await db.execute(stmt_u)).scalars().first()

    if not dosen:
        raise HTTPException(status_code=404, detail="Dosen tidak ditemukan.")
    
    dosen.full_name = full_name.strip()
    dosen.username = clean_uname
    if password and password.strip():
        dosen.password = get_password_hash(password.strip())
    
    try:
        await db.commit()
    except Exception as e:
        await db.rollback()
        raise HTTPException(status_code=400, detail=f"Gagal memperbarui dosen: {e}")
    target_url = redirect_to if redirect_to else "/admin/dosen?msg=Data+dosen+berhasil+diperbarui"
    return RedirectResponse(url=target_url, status_code=302)

@router.post("/dosen/{user_id}/delete")
async def delete_dosen(
    user_id: str,
    redirect_to: Optional[str] = Form(None),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(admin_only)
):
    clean_id = user_id.strip()
    stmt = select(User).where(func.lower(func.trim(User.id)) == func.lower(clean_id))
    user_item = (await db.execute(stmt)).scalars().first()
    if user_item:
        await db.delete(user_item)
        await db.commit()
    target_url = redirect_to if redirect_to else "/admin/dosen?msg=Data+dosen+berhasil+dihapus"
    return RedirectResponse(url=target_url, status_code=302)

# --- CRUD MAHASISWA ---
@router.get("/mahasiswa", response_class=HTMLResponse)
async def list_mahasiswa(
    request: Request,
    current_user: User = Depends(admin_only),
    db: AsyncSession = Depends(get_db)
):
    stmt = select(User).where(User.role == "mahasiswa").order_by(User.id)
    mhs_list = (await db.execute(stmt)).scalars().all()
    return templates.TemplateResponse("admin/mahasiswa.html", {
        "request": request,
        "current_user": current_user,
        "active_menu": "mahasiswa",
        "mahasiswa_list": mhs_list
    })

@router.get("/mahasiswa/create")
async def get_create_mahasiswa_fallback():
    return RedirectResponse(url="/admin/users?tab=mahasiswa", status_code=302)

@router.post("/mahasiswa/create")
async def create_mahasiswa(
    nim: str = Form(...),
    username: str = Form(...),
    full_name: str = Form(...),
    password: str = Form(...),
    semester_aktif: int = Form(1),
    redirect_to: Optional[str] = Form(None),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(admin_only)
):
    clean_nim = nim.strip()
    clean_name = full_name.strip()
    clean_uname = username.strip()
    clean_pwd = password.strip()

    target_base = redirect_to if redirect_to else "/admin/mahasiswa"
    sep = "&" if "?" in target_base else "?"

    if not (1 <= len(clean_nim) <= 50):
        msg = urllib.parse.quote("Panjang NIM harus antara 1 sampai 50 karakter.")
        return RedirectResponse(url=f"{target_base}{sep}error={msg}", status_code=302)

    if not (1 <= len(clean_name) <= 150):
        msg = urllib.parse.quote("Panjang nama lengkap harus antara 1 sampai 150 karakter.")
        return RedirectResponse(url=f"{target_base}{sep}error={msg}", status_code=302)

    if not (1 <= len(clean_uname) <= 100):
        msg = urllib.parse.quote("Panjang username harus antara 1 sampai 100 karakter.")
        return RedirectResponse(url=f"{target_base}{sep}error={msg}", status_code=302)

    if not (1 <= semester_aktif <= 14):
        msg = urllib.parse.quote("Semester aktif harus berada pada rentang 1 sampai 14.")
        return RedirectResponse(url=f"{target_base}{sep}error={msg}", status_code=302)

    if not (8 <= len(clean_pwd) <= 255):
        msg = urllib.parse.quote("Panjang password harus antara 8 sampai 255 karakter.")
        return RedirectResponse(url=f"{target_base}{sep}error={msg}", status_code=302)

    # 1. Cek apakah NIM/ID sudah ada di database
    stmt_check_id = select(User).where(func.lower(func.trim(User.id)) == func.lower(clean_nim))
    existing_id = (await db.execute(stmt_check_id)).scalars().first()
    if existing_id:
        msg = urllib.parse.quote(f"NIM/ID '{clean_nim}' sudah terdaftar pada akun: {existing_id.full_name} (Role: {existing_id.role.capitalize()}). Gunakan NIM/ID lain.")
        return RedirectResponse(url=f"{target_base}{sep}error={msg}", status_code=302)

    # 2. Cek apakah Username login sudah digunakan
    stmt_check_uname = select(User).where(func.lower(func.trim(User.username)) == func.lower(clean_uname))
    existing_uname = (await db.execute(stmt_check_uname)).scalars().first()
    if existing_uname:
        msg = urllib.parse.quote(f"Username login '{clean_uname}' sudah digunakan oleh pengguna: {existing_uname.full_name} (ID: {existing_uname.id}). Silakan gunakan username login yang berbeda.")
        return RedirectResponse(url=f"{target_base}{sep}error={msg}", status_code=302)

    hashed_pwd = get_password_hash(clean_pwd)
    new_user = User(
        id=clean_nim,
        username=clean_uname,
        full_name=clean_name,
        password=hashed_pwd,
        role="mahasiswa",
        semester_aktif=semester_aktif
    )
    db.add(new_user)
    try:
        await db.commit()
    except Exception as e:
        await db.rollback()
        msg = "Gagal+menambah+mahasiswa.+ID+atau+Username+mungkin+sudah+ada."
        target_base = redirect_to if redirect_to else "/admin/mahasiswa"
        sep = "&" if "?" in target_base else "?"
        return RedirectResponse(url=f"{target_base}{sep}error={msg}", status_code=302)

    target_base = redirect_to if redirect_to else "/admin/mahasiswa"
    sep = "&" if "?" in target_base else "?"
    return RedirectResponse(url=f"{target_base}{sep}msg=Data+mahasiswa+berhasil+ditambahkan", status_code=302)

@router.get("/mahasiswa/{user_id}/update")
async def get_update_mahasiswa_fallback(user_id: str):
    return RedirectResponse(url="/admin/mahasiswa", status_code=302)

@router.post("/mahasiswa/{user_id}/update")
async def update_mahasiswa(
    user_id: str,
    full_name: str = Form(...),
    username: str = Form(...),
    password: Optional[str] = Form(None),
    redirect_to: Optional[str] = Form(None),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(admin_only)
):
    clean_id = user_id.strip()
    clean_uname = username.strip()

    stmt = select(User).where(func.lower(func.trim(User.id)) == func.lower(clean_id))
    mhs = (await db.execute(stmt)).scalars().first()
    if not mhs:
        stmt_u = select(User).where(func.lower(func.trim(User.username)) == func.lower(clean_uname))
        mhs = (await db.execute(stmt_u)).scalars().first()

    if not mhs:
        raise HTTPException(status_code=404, detail="Mahasiswa tidak ditemukan.")
    
    mhs.full_name = full_name.strip()
    mhs.username = clean_uname
    if password and password.strip():
        mhs.password = get_password_hash(password.strip())
    
    try:
        await db.commit()
    except Exception as e:
        await db.rollback()
        raise HTTPException(status_code=400, detail=f"Gagal memperbarui mahasiswa: {e}")
    target_url = redirect_to if redirect_to else "/admin/mahasiswa?msg=Data+mahasiswa+berhasil+diperbarui"
    return RedirectResponse(url=target_url, status_code=302)

@router.post("/mahasiswa/{user_id}/delete")
async def delete_mahasiswa(
    user_id: str,
    redirect_to: Optional[str] = Form(None),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(admin_only)
):
    clean_id = user_id.strip()
    stmt = select(User).where(func.lower(func.trim(User.id)) == func.lower(clean_id))
    user_item = (await db.execute(stmt)).scalars().first()
    if user_item:
        await db.delete(user_item)
        await db.commit()
    target_url = redirect_to if redirect_to else "/admin/mahasiswa?msg=Data+mahasiswa+berhasil+dihapus"
    return RedirectResponse(url=target_url, status_code=302)

# --- CRUD KELAS ---
@router.get("/kelas", response_class=HTMLResponse)
async def list_kelas(
    request: Request,
    current_user: User = Depends(admin_only),
    db: AsyncSession = Depends(get_db)
):
    stmt = select(Kelas).order_by(Kelas.name)
    kelas_list = (await db.execute(stmt)).scalars().all()
    return templates.TemplateResponse("admin/kelas.html", {
        "request": request,
        "current_user": current_user,
        "active_menu": "kelas",
        "kelas_list": kelas_list
    })

@router.post("/kelas/create")
async def create_kelas(
    name: str = Form(...),
    angkatan: str = Form(...),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(admin_only)
):
    clean_name = name.strip()
    clean_angkatan = angkatan.strip()

    if not (1 <= len(clean_name) <= 100):
        msg = urllib.parse.quote("Panjang nama kelas harus antara 1 sampai 100 karakter.")
        return RedirectResponse(url=f"/admin/kelas?error={msg}", status_code=302)

    if not (4 <= len(clean_angkatan) <= 20):
        msg = urllib.parse.quote("Panjang angkatan harus antara 4 sampai 20 karakter.")
        return RedirectResponse(url=f"/admin/kelas?error={msg}", status_code=302)

    new_kelas = Kelas(name=clean_name, angkatan=clean_angkatan, created_by=current_user.id)
    db.add(new_kelas)
    await db.commit()
    return RedirectResponse(url="/admin/kelas?msg=Data+kelas+berhasil+ditambahkan", status_code=302)

@router.get("/kelas/{kelas_id}/update")
async def get_update_kelas_fallback(kelas_id: int):
    return RedirectResponse(url="/admin/kelas", status_code=302)

@router.post("/kelas/{kelas_id}/update")
async def update_kelas(
    kelas_id: int,
    name: str = Form(...),
    angkatan: str = Form(...),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(admin_only)
):
    clean_name = name.strip()
    clean_angkatan = angkatan.strip()

    if not (1 <= len(clean_name) <= 100):
        msg = urllib.parse.quote("Panjang nama kelas harus antara 1 sampai 100 karakter.")
        return RedirectResponse(url=f"/admin/kelas?error={msg}", status_code=302)

    if not (4 <= len(clean_angkatan) <= 20):
        msg = urllib.parse.quote("Panjang angkatan harus antara 4 sampai 20 karakter.")
        return RedirectResponse(url=f"/admin/kelas?error={msg}", status_code=302)

    stmt = select(Kelas).where(Kelas.id == kelas_id)
    kelas_item = (await db.execute(stmt)).scalars().first()
    if not kelas_item:
        raise HTTPException(status_code=404, detail="Kelas tidak ditemukan.")
    
    kelas_item.name = clean_name
    kelas_item.angkatan = clean_angkatan
    
    try:
        await db.commit()
    except Exception as e:
        await db.rollback()
        raise HTTPException(status_code=400, detail=f"Gagal memperbarui kelas: {e}")
    return RedirectResponse(url="/admin/kelas?msg=Data+kelas+berhasil+diperbarui", status_code=302)

@router.post("/kelas/{kelas_id}/delete")
async def delete_kelas(
    kelas_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(admin_only)
):
    stmt = select(Kelas).where(Kelas.id == kelas_id)
    kelas_item = (await db.execute(stmt)).scalars().first()
    if kelas_item:
        await db.delete(kelas_item)
        await db.commit()
    return RedirectResponse(url="/admin/kelas?msg=Data+kelas+berhasil+dihapus", status_code=302)

# --- CRUD MATA KULIAH & PENUGASAN PERKULIAHAN ---
@router.get("/matakuliah", response_class=HTMLResponse)
async def list_matakuliah(
    request: Request,
    tab: str = "matakuliah",
    current_user: User = Depends(admin_only),
    db: AsyncSession = Depends(get_db)
):
    stmt = select(MataKuliah).order_by(MataKuliah.kode_mk)
    mk_list = (await db.execute(stmt)).scalars().all()

    perkuliahan_stmt = select(Perkuliahan).options(
        selectinload(Perkuliahan.mata_kuliah),
        selectinload(Perkuliahan.lecturer),
        selectinload(Perkuliahan.kelas)
    ).order_by(Perkuliahan.id.desc())
    perkuliahan_list = (await db.execute(perkuliahan_stmt)).scalars().all()

    dosen_list = (await db.execute(select(User).where(User.role == "dosen").order_by(User.full_name))).scalars().all()
    kelas_list = (await db.execute(select(Kelas).order_by(Kelas.name))).scalars().all()

    return templates.TemplateResponse("admin/matakuliah.html", {
        "request": request,
        "current_user": current_user,
        "active_menu": "matakuliah",
        "active_tab": tab if tab in ["matakuliah", "penugasan"] else "matakuliah",
        "mk_list": mk_list,
        "perkuliahan_list": perkuliahan_list,
        "dosen_list": dosen_list,
        "kelas_list": kelas_list
    })

@router.post("/matakuliah/create")
async def create_matakuliah(
    kode_mk: str = Form(...),
    name: str = Form(...),
    sks: int = Form(3),
    semester: int = Form(1),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(admin_only)
):
    clean_kode = kode_mk.strip()
    clean_name = name.strip()

    if not (1 <= len(clean_kode) <= 30):
        msg = urllib.parse.quote("Panjang kode MK harus antara 1 sampai 30 karakter.")
        return RedirectResponse(url=f"/admin/matakuliah?tab=matakuliah&error={msg}", status_code=302)

    if not (1 <= len(clean_name) <= 150):
        msg = urllib.parse.quote("Panjang nama mata kuliah harus antara 1 sampai 150 karakter.")
        return RedirectResponse(url=f"/admin/matakuliah?tab=matakuliah&error={msg}", status_code=302)

    if not (1 <= sks <= 6):
        msg = urllib.parse.quote("Beban SKS harus antara 1 sampai 6.")
        return RedirectResponse(url=f"/admin/matakuliah?tab=matakuliah&error={msg}", status_code=302)

    if not (1 <= semester <= 8):
        msg = urllib.parse.quote("Semester kurikulum harus antara 1 sampai 8.")
        return RedirectResponse(url=f"/admin/matakuliah?tab=matakuliah&error={msg}", status_code=302)

    new_mk = MataKuliah(kode_mk=clean_kode, name=clean_name, sks=sks, semester=semester, created_by=current_user.id)
    db.add(new_mk)
    await db.commit()
    return RedirectResponse(url="/admin/matakuliah?tab=matakuliah&msg=Mata+kuliah+berhasil+ditambahkan", status_code=302)

@router.get("/matakuliah/{mk_id}/update")
async def get_update_matakuliah_fallback(mk_id: int):
    return RedirectResponse(url="/admin/matakuliah?tab=matakuliah", status_code=302)

@router.post("/matakuliah/{mk_id}/update")
async def update_matakuliah(
    mk_id: int,
    kode_mk: str = Form(...),
    name: str = Form(...),
    sks: int = Form(3),
    semester: int = Form(1),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(admin_only)
):
    clean_kode = kode_mk.strip()
    clean_name = name.strip()

    if not (1 <= len(clean_kode) <= 30):
        msg = urllib.parse.quote("Panjang kode MK harus antara 1 sampai 30 karakter.")
        return RedirectResponse(url=f"/admin/matakuliah?tab=matakuliah&error={msg}", status_code=302)

    if not (1 <= len(clean_name) <= 150):
        msg = urllib.parse.quote("Panjang nama mata kuliah harus antara 1 sampai 150 karakter.")
        return RedirectResponse(url=f"/admin/matakuliah?tab=matakuliah&error={msg}", status_code=302)

    if not (1 <= sks <= 6):
        msg = urllib.parse.quote("Beban SKS harus antara 1 sampai 6.")
        return RedirectResponse(url=f"/admin/matakuliah?tab=matakuliah&error={msg}", status_code=302)

    if not (1 <= semester <= 8):
        msg = urllib.parse.quote("Semester kurikulum harus antara 1 sampai 8.")
        return RedirectResponse(url=f"/admin/matakuliah?tab=matakuliah&error={msg}", status_code=302)

    stmt = select(MataKuliah).where(MataKuliah.id == mk_id)
    mk = (await db.execute(stmt)).scalars().first()
    if not mk:
        raise HTTPException(status_code=404, detail="Mata kuliah tidak ditemukan.")
    
    mk.kode_mk = clean_kode
    mk.name = clean_name
    mk.sks = sks
    mk.semester = semester
    
    try:
        await db.commit()
    except Exception as e:
        await db.rollback()
        raise HTTPException(status_code=400, detail=f"Gagal memperbarui mata kuliah: {e}")
    return RedirectResponse(url="/admin/matakuliah?tab=matakuliah&msg=Mata+kuliah+berhasil+diperbarui", status_code=302)

@router.post("/matakuliah/{mk_id}/delete")
async def delete_matakuliah(
    mk_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(admin_only)
):
    stmt = select(MataKuliah).where(MataKuliah.id == mk_id).options(
        selectinload(MataKuliah.perkuliahan_list).selectinload(Perkuliahan.modules).selectinload(Module.chapters).selectinload(Chapter.subchapters)
    )
    mk_item = (await db.execute(stmt)).scalars().first()
    if mk_item:
        module_ids = []
        chapter_ids = []
        subchapter_ids = []
        for p in mk_item.perkuliahan_list:
            for m in p.modules:
                module_ids.append(m.id)
                for c in m.chapters:
                    chapter_ids.append(c.id)
                    for s in c.subchapters:
                        subchapter_ids.append(s.id)

        if module_ids:
            await db.execute(delete(Schedule).where(Schedule.segment_level == "module", Schedule.segment_ref_id.in_(module_ids)))
            await db.execute(delete(TestAttempt).where(TestAttempt.segment_level == "module", TestAttempt.segment_ref_id.in_(module_ids)))
            await db.execute(delete(Reflection).where(Reflection.segment_level == "module", Reflection.segment_ref_id.in_(module_ids)))
        if chapter_ids:
            await db.execute(delete(Schedule).where(Schedule.segment_level == "chapter", Schedule.segment_ref_id.in_(chapter_ids)))
            await db.execute(delete(TestAttempt).where(TestAttempt.segment_level == "chapter", TestAttempt.segment_ref_id.in_(chapter_ids)))
            await db.execute(delete(Reflection).where(Reflection.segment_level == "chapter", Reflection.segment_ref_id.in_(chapter_ids)))
        if subchapter_ids:
            await db.execute(delete(Schedule).where(Schedule.segment_level.in_(["subchapter", "pretest"]), Schedule.segment_ref_id.in_(subchapter_ids)))
            await db.execute(delete(TestAttempt).where(TestAttempt.segment_level.in_(["subchapter", "pretest"]), TestAttempt.segment_ref_id.in_(subchapter_ids)))
            await db.execute(delete(Reflection).where(Reflection.segment_level.in_(["subchapter", "pretest"]), Reflection.segment_ref_id.in_(subchapter_ids)))

        await db.delete(mk_item)
        await db.commit()
    return RedirectResponse(url="/admin/matakuliah?tab=matakuliah&msg=Mata+kuliah+berhasil+dihapus", status_code=302)

# --- CRUD PENUGASAN PERKULIAHAN ---
@router.get("/perkuliahan", response_class=HTMLResponse)
async def list_perkuliahan():
    return RedirectResponse(url="/admin/matakuliah?tab=penugasan", status_code=302)
    perkuliahan_stmt = select(Perkuliahan).options(
        selectinload(Perkuliahan.mata_kuliah),
        selectinload(Perkuliahan.lecturer),
        selectinload(Perkuliahan.kelas)
    )
    perkuliahan_list = (await db.execute(perkuliahan_stmt)).scalars().all()

    dosen_list = (await db.execute(select(User).where(User.role == "dosen"))).scalars().all()
    
    # Ambil mahasiswa yang BELUM memiliki kelas
    all_enrolled_ids_stmt = select(MahasiswaKelas.mahasiswa_id)
    all_enrolled_ids = (await db.execute(all_enrolled_ids_stmt)).scalars().all()
    all_enrolled_ids = list(set([uid for uid in all_enrolled_ids if uid]))

    if all_enrolled_ids:
        mhs_stmt = select(User).where(User.role == "mahasiswa", User.id.not_in(all_enrolled_ids)).order_by(User.full_name)
    else:
        mhs_stmt = select(User).where(User.role == "mahasiswa").order_by(User.full_name)
    mhs_list = (await db.execute(mhs_stmt)).scalars().all()

    kelas_list = (await db.execute(select(Kelas))).scalars().all()
    mk_list = (await db.execute(select(MataKuliah))).scalars().all()

    enrollment_stmt = select(MahasiswaKelas).options(
        selectinload(MahasiswaKelas.mahasiswa),
        selectinload(MahasiswaKelas.kelas)
    )
    enrollments = (await db.execute(enrollment_stmt)).scalars().all()

    return templates.TemplateResponse("admin/perkuliahan.html", {
        "request": request,
        "current_user": current_user,
        "active_menu": "perkuliahan",
        "perkuliahan_list": perkuliahan_list,
        "dosen_list": dosen_list,
        "mhs_list": mhs_list,
        "kelas_list": kelas_list,
        "mk_list": mk_list,
        "enrollments": enrollments
    })

@router.post("/perkuliahan/create")
async def create_perkuliahan(
    mata_kuliah_id: int = Form(...),
    lecturer_id: str = Form(...),
    kelas_id: int = Form(...),
    semester_aktif: str = Form("Ganjil"),
    tahun_ajaran: str = Form("2025/2026"),
    hari: Optional[str] = Form(None),
    jam_mulai: Optional[str] = Form(None),
    jam_selesai: Optional[str] = Form(None),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(admin_only)
):
    clean_ta = tahun_ajaran.strip()
    clean_lecturer = lecturer_id.strip()

    if not mata_kuliah_id or not clean_lecturer or not kelas_id:
        msg = urllib.parse.quote("Kelengkapan entitas tidak valid. Mata kuliah, dosen pengampu, dan kelas harus dipilih.")
        return RedirectResponse(url=f"/admin/matakuliah?tab=penugasan&error={msg}", status_code=302)

    if not (9 <= len(clean_ta) <= 20):
        msg = urllib.parse.quote("Format tahun ajaran harus antara 9 sampai 20 karakter (mis. 2025/2026).")
        return RedirectResponse(url=f"/admin/matakuliah?tab=penugasan&error={msg}", status_code=302)

    new_p = Perkuliahan(
        mata_kuliah_id=mata_kuliah_id,
        lecturer_id=clean_lecturer,
        kelas_id=kelas_id,
        semester_aktif=semester_aktif.strip(),
        tahun_ajaran=clean_ta,
        hari=hari.strip() if hari and hari.strip() else None,
        jam_mulai=jam_mulai.strip() if jam_mulai and jam_mulai.strip() else None,
        jam_selesai=jam_selesai.strip() if jam_selesai and jam_selesai.strip() else None,
        assigned_by=current_user.id
    )
    db.add(new_p)
    await db.commit()
    return RedirectResponse(url="/admin/matakuliah?tab=penugasan&msg=Penugasan+perkuliahan+berhasil+dibuat", status_code=302)

@router.get("/perkuliahan/{p_id}/update")
async def get_update_perkuliahan_fallback(p_id: int):
    return RedirectResponse(url="/admin/matakuliah?tab=penugasan", status_code=302)

@router.post("/perkuliahan/{p_id}/update")
async def update_perkuliahan(
    p_id: int,
    mata_kuliah_id: int = Form(...),
    lecturer_id: str = Form(...),
    kelas_id: int = Form(...),
    semester_aktif: str = Form(...),
    tahun_ajaran: str = Form(...),
    hari: Optional[str] = Form(None),
    jam_mulai: Optional[str] = Form(None),
    jam_selesai: Optional[str] = Form(None),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(admin_only)
):
    clean_ta = tahun_ajaran.strip()
    clean_lecturer = lecturer_id.strip()

    if not mata_kuliah_id or not clean_lecturer or not kelas_id:
        msg = urllib.parse.quote("Kelengkapan entitas tidak valid. Mata kuliah, dosen pengampu, dan kelas harus dipilih.")
        return RedirectResponse(url=f"/admin/matakuliah?tab=penugasan&error={msg}", status_code=302)

    if not (9 <= len(clean_ta) <= 20):
        msg = urllib.parse.quote("Format tahun ajaran harus antara 9 sampai 20 karakter (mis. 2025/2026).")
        return RedirectResponse(url=f"/admin/matakuliah?tab=penugasan&error={msg}", status_code=302)

    stmt = select(Perkuliahan).where(Perkuliahan.id == p_id)
    p = (await db.execute(stmt)).scalars().first()
    if not p:
        raise HTTPException(status_code=404, detail="Penugasan perkuliahan tidak ditemukan.")
    
    p.mata_kuliah_id = mata_kuliah_id
    p.lecturer_id = clean_lecturer
    p.kelas_id = kelas_id
    p.semester_aktif = semester_aktif.strip()
    p.tahun_ajaran = clean_ta
    p.hari = hari.strip() if hari and hari.strip() else None
    p.jam_mulai = jam_mulai.strip() if jam_mulai and jam_mulai.strip() else None
    p.jam_selesai = jam_selesai.strip() if jam_selesai and jam_selesai.strip() else None
    
    try:
        await db.commit()
    except Exception as e:
        await db.rollback()
        raise HTTPException(status_code=400, detail=f"Gagal memperbarui penugasan perkuliahan: {e}")
    return RedirectResponse(url="/admin/matakuliah?tab=penugasan&msg=Penugasan+perkuliahan+berhasil+diperbarui", status_code=302)

@router.post("/perkuliahan/{p_id}/delete")
async def delete_perkuliahan(
    p_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(admin_only)
):
    stmt = select(Perkuliahan).where(Perkuliahan.id == p_id).options(
        selectinload(Perkuliahan.modules).selectinload(Module.chapters).selectinload(Chapter.subchapters)
    )
    p_item = (await db.execute(stmt)).scalars().first()
    if p_item:
        # Hapus seluruh schedules mahasiswa yang terkait dengan modul, bab, subbab di perkuliahan ini
        module_ids = [m.id for m in p_item.modules]
        chapter_ids = [c.id for m in p_item.modules for c in m.chapters]
        subchapter_ids = [s.id for m in p_item.modules for c in m.chapters for s in c.subchapters]

        if module_ids:
            await db.execute(delete(Schedule).where(Schedule.segment_level == "module", Schedule.segment_ref_id.in_(module_ids)))
            await db.execute(delete(TestAttempt).where(TestAttempt.segment_level == "module", TestAttempt.segment_ref_id.in_(module_ids)))
            await db.execute(delete(Reflection).where(Reflection.segment_level == "module", Reflection.segment_ref_id.in_(module_ids)))
        if chapter_ids:
            await db.execute(delete(Schedule).where(Schedule.segment_level == "chapter", Schedule.segment_ref_id.in_(chapter_ids)))
            await db.execute(delete(TestAttempt).where(TestAttempt.segment_level == "chapter", TestAttempt.segment_ref_id.in_(chapter_ids)))
            await db.execute(delete(Reflection).where(Reflection.segment_level == "chapter", Reflection.segment_ref_id.in_(chapter_ids)))
        if subchapter_ids:
            await db.execute(delete(Schedule).where(Schedule.segment_level.in_(["subchapter", "pretest"]), Schedule.segment_ref_id.in_(subchapter_ids)))
            await db.execute(delete(TestAttempt).where(TestAttempt.segment_level.in_(["subchapter", "pretest"]), TestAttempt.segment_ref_id.in_(subchapter_ids)))
            await db.execute(delete(Reflection).where(Reflection.segment_level.in_(["subchapter", "pretest"]), Reflection.segment_ref_id.in_(subchapter_ids)))

        await db.delete(p_item)
        await db.commit()
    return RedirectResponse(url="/admin/matakuliah?tab=penugasan&msg=Penugasan+perkuliahan+berhasil+dibatalkan", status_code=302)

@router.post("/enrollment/create")
async def create_enrollment(
    mahasiswa_id: str = Form(...),
    kelas_id: int = Form(...),
    tahun_ajaran: str = Form("2025/2026"),
    redirect_to: Optional[str] = Form(None),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(admin_only)
):
    # Check if student is already enrolled in this class
    existing_stmt = select(MahasiswaKelas).where(
        MahasiswaKelas.mahasiswa_id == mahasiswa_id,
        MahasiswaKelas.kelas_id == kelas_id
    )
    existing = (await db.execute(existing_stmt)).scalars().first()
    if existing:
        msg = urllib.parse.quote("Mahasiswa tersebut sudah terdaftar di kelas ini.")
        target_url = redirect_to if redirect_to else f"/admin/kelas/{kelas_id}?error={msg}"
        return RedirectResponse(url=target_url, status_code=302)

    # Check current student count in this class (Max 50 mahasiswa)
    current_count = (await db.execute(
        select(func.count(MahasiswaKelas.id)).where(MahasiswaKelas.kelas_id == kelas_id)
    )).scalar() or 0
    if current_count >= 50:
        msg = urllib.parse.quote("Kelas sudah mencapai kuota maksimal (50 mahasiswa).")
        target_url = redirect_to if redirect_to else f"/admin/kelas/{kelas_id}?error={msg}"
        return RedirectResponse(url=target_url, status_code=302)

    new_e = MahasiswaKelas(mahasiswa_id=mahasiswa_id, kelas_id=kelas_id, tahun_ajaran=tahun_ajaran)
    db.add(new_e)
    await db.commit()
    target_url = redirect_to if redirect_to else f"/admin/kelas/{kelas_id}?msg=Mahasiswa+berhasil+didaftarkan+ke+kelas"
    return RedirectResponse(url=target_url, status_code=302)

@router.get("/enrollment/{e_id}/update")
async def get_update_enrollment_fallback(e_id: int):
    return RedirectResponse(url="/admin/perkuliahan", status_code=302)

@router.post("/enrollment/{e_id}/update")
async def update_enrollment(
    e_id: int,
    mahasiswa_id: str = Form(...),
    kelas_id: int = Form(...),
    tahun_ajaran: str = Form(...),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(admin_only)
):
    stmt = select(MahasiswaKelas).where(MahasiswaKelas.id == e_id)
    e = (await db.execute(stmt)).scalars().first()
    if not e:
        raise HTTPException(status_code=404, detail="Keanggotaan kelas tidak ditemukan.")
    
    e.mahasiswa_id = mahasiswa_id
    e.kelas_id = kelas_id
    e.tahun_ajaran = tahun_ajaran.strip()
    
    try:
        await db.commit()
    except Exception as exc:
        await db.rollback()
        raise HTTPException(status_code=400, detail=f"Gagal memperbarui keanggotaan kelas: {exc}")
    return RedirectResponse(url="/admin/perkuliahan?msg=Keanggotaan+kelas+berhasil+diperbarui", status_code=302)

@router.post("/enrollment/{e_id}/delete")
async def delete_enrollment(
    e_id: int,
    redirect_to: Optional[str] = Form(None),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(admin_only)
):
    stmt = select(MahasiswaKelas).where(MahasiswaKelas.id == e_id)
    e_item = (await db.execute(stmt)).scalars().first()
    if e_item:
        kelas_id = e_item.kelas_id
        await db.delete(e_item)
        await db.commit()
        if redirect_to:
            return RedirectResponse(url=redirect_to, status_code=302)
        return RedirectResponse(url=f"/admin/kelas/{kelas_id}?msg=Mahasiswa+berhasil+dikeluarkan+dari+kelas", status_code=302)
    return RedirectResponse(url="/admin/perkuliahan?msg=Mahasiswa+berhasil+dikeluarkan+dari+kelas", status_code=302)

# --- USER MANAGEMENT & PROFIL VIEW ---
@router.get("/users", response_class=HTMLResponse)
async def user_management(
    request: Request,
    tab: str = "dosen",
    kelas_id: Optional[str] = None,
    current_user: User = Depends(admin_only),
    db: AsyncSession = Depends(get_db)
):
    kelas_stmt = select(Kelas).order_by(Kelas.name)
    kelas_list = (await db.execute(kelas_stmt)).scalars().all()

    dosen_stmt = select(User).where(User.role == "dosen").order_by(User.full_name)
    dosen_list = (await db.execute(dosen_stmt)).scalars().all()

    if kelas_id and kelas_id != "all":
        if kelas_id == "unassigned":
            enrolled_ids_stmt = select(MahasiswaKelas.mahasiswa_id)
            enrolled_ids = (await db.execute(enrolled_ids_stmt)).scalars().all()
            enrolled_ids = [uid for uid in enrolled_ids if uid]
            if enrolled_ids:
                mhs_stmt = select(User).where(User.role == "mahasiswa", User.id.not_in(enrolled_ids)).order_by(User.id)
            else:
                mhs_stmt = select(User).where(User.role == "mahasiswa").order_by(User.id)
        else:
            try:
                kid = int(kelas_id)
                mhs_stmt = (
                    select(User)
                    .join(MahasiswaKelas, User.id == MahasiswaKelas.mahasiswa_id)
                    .where(User.role == "mahasiswa", MahasiswaKelas.kelas_id == kid)
                    .order_by(User.id)
                )
            except ValueError:
                mhs_stmt = select(User).where(User.role == "mahasiswa").order_by(User.id)
    else:
        mhs_stmt = select(User).where(User.role == "mahasiswa").order_by(User.id)

    mhs_list = (await db.execute(mhs_stmt)).scalars().all()

    student_classes_map = {}
    if mhs_list:
        mhs_ids = [m.id for m in mhs_list]
        mk_stmt = (
            select(MahasiswaKelas)
            .options(selectinload(MahasiswaKelas.kelas))
            .where(MahasiswaKelas.mahasiswa_id.in_(mhs_ids))
        )
        enrollments = (await db.execute(mk_stmt)).scalars().all()
        for e in enrollments:
            if e.mahasiswa_id not in student_classes_map:
                student_classes_map[e.mahasiswa_id] = []
            if e.kelas:
                student_classes_map[e.mahasiswa_id].append(e.kelas.name)

    return templates.TemplateResponse("admin/user_management.html", {
        "request": request,
        "current_user": current_user,
        "active_menu": "user_management",
        "active_tab": tab if tab in ["dosen", "mahasiswa"] else "dosen",
        "dosen_list": dosen_list,
        "mahasiswa_list": mhs_list,
        "kelas_list": kelas_list,
        "selected_kelas_id": kelas_id or "all",
        "student_classes_map": student_classes_map
    })

admin_or_dosen = require_role(["admin", "dosen"])

@router.get("/users/{user_id}/profile", response_class=HTMLResponse)
async def user_profile(
    request: Request,
    user_id: str,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    clean_id = user_id.strip()
    stmt = select(User).where(func.lower(func.trim(User.id)) == func.lower(clean_id))
    target_user = (await db.execute(stmt)).scalars().first()
    if not target_user:
        raise HTTPException(status_code=404, detail="Pengguna tidak ditemukan.")

    if current_user.role == "mahasiswa" and current_user.id != target_user.id:
        raise HTTPException(status_code=403, detail="Mahasiswa hanya diizinkan melihat profil miliknya sendiri.")

    assigned_courses = []
    class_memberships = []
    test_history = []
    retention_stats = []

    if target_user.role == "dosen":
        p_stmt = select(Perkuliahan).options(
            selectinload(Perkuliahan.mata_kuliah),
            selectinload(Perkuliahan.kelas)
        ).where(Perkuliahan.lecturer_id == target_user.id)
        assigned_courses = (await db.execute(p_stmt)).scalars().all()
    elif target_user.role == "mahasiswa":
        m_stmt = select(MahasiswaKelas).options(
            selectinload(MahasiswaKelas.kelas)
        ).where(MahasiswaKelas.mahasiswa_id == target_user.id)
        class_memberships = (await db.execute(m_stmt)).scalars().all()

        t_stmt = select(TestAttempt).where(TestAttempt.student_id == target_user.id).order_by(TestAttempt.created_at.desc())
        test_history = (await db.execute(t_stmt)).scalars().all()

        s_stmt = select(Schedule).where(Schedule.student_id == target_user.id)
        retention_stats = (await db.execute(s_stmt)).scalars().all()

    return templates.TemplateResponse("admin/user_profile.html", {
        "request": request,
        "current_user": current_user,
        "target_user": target_user,
        "assigned_courses": assigned_courses,
        "class_memberships": class_memberships,
        "test_history": test_history,
        "retention_stats": retention_stats,
        "active_menu": "user_management" if current_user.role == "admin" else "dashboard"
    })

@router.get("/users/{user_id}/update")
async def get_update_user_profile_redirect(user_id: str):
    return RedirectResponse(url=f"/admin/users/{user_id.strip()}/profile", status_code=status.HTTP_303_SEE_OTHER)

@router.post("/users/{user_id}/update")
async def update_user_profile(
    user_id: str,
    full_name: str = Form(...),
    username: Optional[str] = Form(None),
    tahun_masuk: Optional[str] = Form(None),
    semester_aktif: Optional[int] = Form(None),
    new_password: Optional[str] = Form(None),
    back_url: Optional[str] = Form(None),
    avatar_file: Optional[UploadFile] = File(None),
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    import time
    clean_id = user_id.strip()
    stmt = select(User).where(func.lower(func.trim(User.id)) == func.lower(clean_id))
    target_user = (await db.execute(stmt)).scalars().first()
    if not target_user:
        raise HTTPException(status_code=404, detail="Pengguna tidak ditemukan.")

    if current_user.role != "admin" and current_user.id != target_user.id:
        raise HTTPException(status_code=403, detail="Anda tidak diizinkan mengubah data profil pengguna lain.")

    target_user.full_name = full_name.strip()
    if username and username.strip():
        target_user.username = username.strip()
    if tahun_masuk is not None:
        target_user.tahun_masuk = tahun_masuk.strip()
    if semester_aktif is not None:
        if not (1 <= semester_aktif <= 14):
            err_msg = urllib.parse.quote("Semester aktif harus berada pada rentang 1 sampai 14.")
            redirect_target = f"/admin/users/{target_user.id}/profile?error={err_msg}"
            if back_url and back_url.strip():
                sep = "&" if "?" in back_url else "?"
                redirect_target += f"{sep}back_url={back_url.strip()}"
            return RedirectResponse(url=redirect_target, status_code=status.HTTP_303_SEE_OTHER)
        target_user.semester_aktif = semester_aktif

    if new_password and new_password.strip():
        clean_new_pwd = new_password.strip()
        if not (8 <= len(clean_new_pwd) <= 255):
            err_msg = urllib.parse.quote("Password baru harus antara 8 sampai 255 karakter.")
            redirect_target = f"/admin/users/{target_user.id}/profile?error={err_msg}"
            if back_url and back_url.strip():
                sep = "&" if "?" in back_url else "?"
                redirect_target += f"{sep}back_url={back_url.strip()}"
            return RedirectResponse(url=redirect_target, status_code=status.HTTP_303_SEE_OTHER)
        target_user.password = get_password_hash(clean_new_pwd)

    # Handle Profile Photo Upload with Strict Sanitization & BVA Validation
    if avatar_file and avatar_file.filename:
        raw_ext = os.path.splitext(os.path.basename(avatar_file.filename))[1].lower()
        if raw_ext not in [".jpg", ".jpeg", ".png", ".webp"]:
            err_msg = urllib.parse.quote("Format berkas avatar tidak didukung. Harap unggah berkas .jpg, .png, atau .webp.")
            redirect_target = f"/admin/users/{target_user.id}/profile?error={err_msg}"
            if back_url and back_url.strip():
                sep = "&" if "?" in back_url else "?"
                redirect_target += f"{sep}back_url={back_url.strip()}"
            return RedirectResponse(url=redirect_target, status_code=status.HTTP_303_SEE_OTHER)

        content = await avatar_file.read()
        if len(content) == 0:
            err_msg = urllib.parse.quote("Berkas foto avatar kosong (0 byte). Harap unggah berkas foto yang valid.")
            redirect_target = f"/admin/users/{target_user.id}/profile?error={err_msg}"
            if back_url and back_url.strip():
                sep = "&" if "?" in back_url else "?"
                redirect_target += f"{sep}back_url={back_url.strip()}"
            return RedirectResponse(url=redirect_target, status_code=status.HTTP_303_SEE_OTHER)

        if len(content) > 5 * 1024 * 1024:
            err_msg = urllib.parse.quote("Ukuran berkas foto avatar melebihi batas maksimal 5 MB.")
            redirect_target = f"/admin/users/{target_user.id}/profile?error={err_msg}"
            if back_url and back_url.strip():
                sep = "&" if "?" in back_url else "?"
                redirect_target += f"{sep}back_url={back_url.strip()}"
            return RedirectResponse(url=redirect_target, status_code=status.HTTP_303_SEE_OTHER)

        upload_dir = "storage/uploads/avatars"
        os.makedirs(upload_dir, exist_ok=True)
        clean_uid = re.sub(r'[^a-zA-Z0-9_-]', '_', target_user.id)
        file_filename = f"avatar_{clean_uid}_{int(time.time())}{raw_ext}"
        file_path = os.path.join(upload_dir, file_filename)
        with open(file_path, "wb") as f:
            f.write(content)
        target_user.avatar_url = f"/storage/uploads/avatars/{file_filename}"

    await db.commit()
    redirect_target = f"/admin/users/{target_user.id}/profile?msg=Data+profil+berhasil+diperbarui!"
    if back_url and back_url.strip():
        sep = "&" if "?" in back_url else "?"
        redirect_target += f"{sep}back_url={back_url.strip()}"

    return RedirectResponse(
        url=redirect_target,
        status_code=status.HTTP_303_SEE_OTHER
    )

@router.post("/users/{user_id}/delete")
async def delete_user(
    user_id: str,
    current_user: User = Depends(admin_only),
    db: AsyncSession = Depends(get_db)
):
    clean_id = user_id.strip()
    stmt = select(User).where(func.lower(func.trim(User.id)) == func.lower(clean_id))
    target_user = (await db.execute(stmt)).scalars().first()
    if target_user:
        role_tab = target_user.role
        await db.delete(target_user)
        await db.commit()
        return RedirectResponse(
            url=f"/admin/users?tab={role_tab}&msg=Pengguna+berhasil+dihapus!",
            status_code=status.HTTP_303_SEE_OTHER
        )
    return RedirectResponse(url="/admin/users", status_code=status.HTTP_303_SEE_OTHER)

# --- DETAIL KELAS & IMPORT CSV/EXCEL ---
@router.get("/kelas/{kelas_id}", response_class=HTMLResponse)
async def class_detail(
    request: Request,
    kelas_id: int,
    current_user: User = Depends(admin_only),
    db: AsyncSession = Depends(get_db)
):
    stmt = select(Kelas).where(Kelas.id == kelas_id)
    kelas_item = (await db.execute(stmt)).scalars().first()
    if not kelas_item:
        raise HTTPException(status_code=404, detail="Kelas tidak ditemukan.")

    mhs_stmt = select(MahasiswaKelas).options(
        selectinload(MahasiswaKelas.mahasiswa)
    ).where(MahasiswaKelas.kelas_id == kelas_id)
    enrolled_students = (await db.execute(mhs_stmt)).scalars().all()

    # Ambil seluruh ID mahasiswa yang SUDAH terdaftar di kelas manapun
    all_enrolled_ids_stmt = select(MahasiswaKelas.mahasiswa_id)
    all_enrolled_ids = (await db.execute(all_enrolled_ids_stmt)).scalars().all()
    all_enrolled_ids = list(set([uid for uid in all_enrolled_ids if uid]))

    if all_enrolled_ids:
        all_students_stmt = select(User).where(
            User.role == "mahasiswa",
            User.id.not_in(all_enrolled_ids)
        ).order_by(User.full_name)
    else:
        all_students_stmt = select(User).where(User.role == "mahasiswa").order_by(User.full_name)

    all_students = (await db.execute(all_students_stmt)).scalars().all()

    return templates.TemplateResponse("admin/kelas_detail.html", {
        "request": request,
        "current_user": current_user,
        "kelas": kelas_item,
        "enrolled_students": enrolled_students,
        "all_students": all_students,
        "active_menu": "kelas"
    })

def parse_student_import_file(filename: str, content: bytes) -> List[dict]:
    """
    Parses uploaded CSV or Excel (.xlsx / .xls) files into a standardized list of dicts.
    Handles semicolon/comma/tab delimiters, BOMs, openpyxl for Excel, and header variations.
    """
    rows_data: List[dict] = []
    ext = filename.lower().rsplit(".", 1)[-1] if "." in filename else ""

    if ext not in ["csv", "xlsx", "xls"]:
        return []

    if ext in ["xlsx", "xls"]:
        try:
            import openpyxl
            wb = openpyxl.load_workbook(io.BytesIO(content), data_only=True)
            sheet = wb.active
            rows = list(sheet.iter_rows(values_only=True))
            if not rows:
                return []
            
            header_idx = 0
            for idx, r in enumerate(rows):
                if any(r):
                    header_idx = idx
                    break

            headers = [str(cell).strip().lower() if cell is not None else "" for cell in rows[header_idx]]
            
            for r in rows[header_idx + 1:]:
                if not any(r):
                    continue
                row_dict = {}
                for idx, h in enumerate(headers):
                    if h and idx < len(r):
                        val = r[idx]
                        if val is not None:
                            if isinstance(val, float) and val.is_integer():
                                val = str(int(val))
                            else:
                                val = str(val).strip()
                        else:
                            val = ""
                        row_dict[h] = val
                if row_dict:
                    rows_data.append(row_dict)
            return rows_data
        except Exception as e:
            logger.error(f"Error parsing Excel file: {e}")
            # Do not fall through to CSV parser on Excel binary files if openpyxl failed
            return []

    try:
        text_content = content.decode("utf-8-sig")
    except UnicodeDecodeError:
        try:
            text_content = content.decode("utf-8")
        except UnicodeDecodeError:
            try:
                text_content = content.decode("latin-1")
            except Exception:
                return []

    text_content = text_content.replace("\r\n", "\n").replace("\r", "\n")
    if not text_content.strip():
        return []

    first_line = text_content.split("\n", 1)[0]
    if ";" in first_line and first_line.count(";") >= first_line.count(","):
        delimiter = ";"
    elif "\t" in first_line and first_line.count("\t") > first_line.count(","):
        delimiter = "\t"
    else:
        delimiter = ","

    try:
        csv_reader = csv.DictReader(io.StringIO(text_content), delimiter=delimiter)
        for row in csv_reader:
            if not row:
                continue
            cleaned_row = {}
            for k, v in row.items():
                if k is not None:
                    clean_k = k.strip().lower()
                    clean_v = v.strip() if isinstance(v, str) else str(v or "").strip()
                    cleaned_row[clean_k] = clean_v
            if cleaned_row:
                rows_data.append(cleaned_row)
    except Exception as e:
        logger.error(f"Error reading CSV: {e}")

    return rows_data


@router.post("/kelas/{kelas_id}/import-students")
async def import_students_csv(
    kelas_id: int,
    file: UploadFile = File(...),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(admin_only)
):
    stmt = select(Kelas).where(Kelas.id == kelas_id)
    kelas_item = (await db.execute(stmt)).scalars().first()
    if not kelas_item:
        raise HTTPException(status_code=404, detail="Kelas tidak ditemukan.")

    raw_filename = file.filename or ""
    ext = raw_filename.lower().rsplit(".", 1)[-1] if "." in raw_filename else ""
    if ext not in ["csv", "xlsx", "xls"]:
        msg = urllib.parse.quote("Format berkas tidak didukung. Harap unggah berkas .csv atau .xlsx.")
        return RedirectResponse(url=f"/admin/kelas/{kelas_id}?error={msg}", status_code=302)

    try:
        content = await file.read()
        if len(content) == 0:
            msg = urllib.parse.quote("Berkas kosong (0 byte). Harap unggah berkas yang memuat data.")
            return RedirectResponse(url=f"/admin/kelas/{kelas_id}?error={msg}", status_code=302)

        if len(content) > 10 * 1024 * 1024:
            msg = urllib.parse.quote("Ukuran berkas melebihi batas maksimal 10 MB.")
            return RedirectResponse(url=f"/admin/kelas/{kelas_id}?error={msg}", status_code=302)

        parsed_rows = parse_student_import_file(raw_filename, content)

        if not parsed_rows:
            msg = urllib.parse.quote("Berkas kosong atau format data tidak valid. Pastikan header tabel sesuai.")
            return RedirectResponse(url=f"/admin/kelas/{kelas_id}?error={msg}", status_code=302)

        if len(parsed_rows) > 500:
            msg = urllib.parse.quote("Jumlah baris data melebihi batas maksimal (maksimal 500 baris per impor).")
            return RedirectResponse(url=f"/admin/kelas/{kelas_id}?error={msg}", status_code=302)

        # Cek kuota kelas maksimal 50 mahasiswa
        current_enrolled_stmt = select(func.count(MahasiswaKelas.id)).where(MahasiswaKelas.kelas_id == kelas_id)
        current_enrolled_count = (await db.execute(current_enrolled_stmt)).scalar() or 0
        if current_enrolled_count >= 50:
            msg = urllib.parse.quote("Kelas sudah mencapai kuota maksimal (50 mahasiswa).")
            return RedirectResponse(url=f"/admin/kelas/{kelas_id}?error={msg}", status_code=302)

        imported_count = 0

        # Hitung tahun ajaran default dari angkatan kelas
        angkatan_str = str(kelas_item.angkatan or "").strip()
        if angkatan_str.isdigit():
            tahun_ajaran_default = f"{angkatan_str}/{int(angkatan_str)+1}"
        else:
            tahun_ajaran_default = "2025/2026"

        for row_clean in parsed_rows:
            nim = (
                row_clean.get("nim")
                or row_clean.get("username")
                or row_clean.get("id")
                or row_clean.get("no. induk")
                or row_clean.get("no induk")
                or row_clean.get("nomor induk")
                or row_clean.get("nrp")
            )
            full_name = (
                row_clean.get("nama mahasiswa")
                or row_clean.get("nama")
                or row_clean.get("full_name")
                or row_clean.get("fullname")
                or row_clean.get("nama lengkap")
            )
            tahun_masuk = (
                row_clean.get("tahun masuk")
                or row_clean.get("angkatan")
                or row_clean.get("tahun_masuk")
                or str(kelas_item.angkatan or "2025")
            )
            semester_str = (
                row_clean.get("semester saat ini")
                or row_clean.get("semester")
                or row_clean.get("semester_aktif")
                or "1"
            )

            if isinstance(nim, float) and nim.is_integer():
                nim = str(int(nim))
            else:
                nim = str(nim or "").strip()

            if isinstance(tahun_masuk, float) and tahun_masuk.is_integer():
                tahun_masuk = str(int(tahun_masuk))
            else:
                tahun_masuk = str(tahun_masuk or "").strip()

            try:
                sem_val = int(float(str(semester_str)))
            except (ValueError, TypeError):
                sem_val = 1

            if not nim or not full_name:
                continue

            existing_user = (await db.execute(
                select(User).where((User.id == nim) | (User.username == nim))
            )).scalars().first()

            if not existing_user:
                initial_pwd = nim if len(nim) >= 8 else f"{nim}12345678"[:8]
                hashed_pwd = get_password_hash(initial_pwd)
                new_user = User(
                    id=nim,
                    username=nim,
                    full_name=full_name,
                    password=hashed_pwd,
                    role="mahasiswa",
                    tahun_masuk=tahun_masuk,
                    semester_aktif=sem_val
                )
                db.add(new_user)
                await db.flush()
            else:
                # Update info mahasiswa jika belum lengkap
                if not existing_user.full_name or existing_user.full_name == nim:
                    existing_user.full_name = full_name
                if not existing_user.tahun_masuk:
                    existing_user.tahun_masuk = tahun_masuk

            existing_enrollment = (await db.execute(
                select(MahasiswaKelas).where(MahasiswaKelas.mahasiswa_id == nim, MahasiswaKelas.kelas_id == kelas_id)
            )).scalars().first()

            if not existing_enrollment:
                if current_enrolled_count + imported_count >= 50:
                    # Kapasitas kelas maksimal 50 mahasiswa tercapai
                    break
                new_enroll = MahasiswaKelas(
                    mahasiswa_id=nim,
                    kelas_id=kelas_id,
                    tahun_ajaran=tahun_ajaran_default
                )
                db.add(new_enroll)
                imported_count += 1

        await db.commit()
        return RedirectResponse(url=f"/admin/kelas/{kelas_id}?msg=Berhasil+mengimpor+{imported_count}+mahasiswa", status_code=302)

    except Exception as e:
        logger.error(f"Error importing students: {e}")
        await db.rollback()
        return RedirectResponse(
            url=f"/admin/kelas/{kelas_id}?error=Gagal+mengimpor+data:+{str(e)[:100]}",
            status_code=302
        )

