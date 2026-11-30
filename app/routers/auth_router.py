from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, status, Form, Request, Response
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models import User
from app.auth import verify_password, create_access_token, get_current_user_from_request
from app.timezone import register_timezone_filters

router = APIRouter(prefix="/auth", tags=["Authentication"])
templates = Jinja2Templates(directory="app/templates")
register_timezone_filters(templates)

@router.get("/login", response_class=HTMLResponse)
async def login_page(
    request: Request,
    reason: Optional[str] = None,
    next: Optional[str] = None,
    current_user: Optional[User] = Depends(get_current_user_from_request)
):
    if current_user:
        if next and next.startswith("/") and not next.startswith("//") and not next.startswith("/auth/"):
            return RedirectResponse(url=next, status_code=302)
        if current_user.role == "admin":
            return RedirectResponse(url="/admin/dashboard", status_code=302)
        elif current_user.role == "dosen":
            return RedirectResponse(url="/lecturer/dashboard", status_code=302)
        else:
            return RedirectResponse(url="/student/dashboard", status_code=302)

    warning_msg = None
    info_msg = None

    if reason == "session_expired":
        warning_msg = "Sesi login Anda telah berakhir demi keamanan. Silakan masuk kembali untuk melanjutkan aktivitas Anda."
    elif reason == "login_required":
        info_msg = "Silakan masuk (login) terlebih dahulu untuk mengakses halaman yang Anda tuju."
    elif reason == "access_denied":
        warning_msg = "Akun Anda tidak memiliki hak akses ke halaman tersebut. Silakan masuk dengan akun yang sesuai."

    return templates.TemplateResponse(
        "auth/login.html",
        {
            "request": request,
            "error": None,
            "warning": warning_msg,
            "info": info_msg,
            "reason": reason,
            "next": next
        }
    )

@router.post("/login")
async def login_post(
    request: Request,
    response: Response,
    username: str = Form(...),
    password: str = Form(...),
    next: Optional[str] = Form(None),
    db: AsyncSession = Depends(get_db)
):
    clean_username = username.strip()
    if not (1 <= len(clean_username) <= 100):
        return templates.TemplateResponse(
            "auth/login.html",
            {
                "request": request,
                "error": "Panjang username harus antara 1 sampai 100 karakter.",
                "warning": None,
                "info": None,
                "reason": None,
                "next": next
            },
            status_code=400
        )

    if not (8 <= len(password) <= 255):
        return templates.TemplateResponse(
            "auth/login.html",
            {
                "request": request,
                "error": "Panjang password harus antara 8 sampai 255 karakter.",
                "warning": None,
                "info": None,
                "reason": None,
                "next": next
            },
            status_code=400
        )

    stmt = select(User).where(User.username == clean_username)
    result = await db.execute(stmt)
    user = result.scalar_one_or_none()

    if not user or not verify_password(password, user.password):
        return templates.TemplateResponse(
            "auth/login.html",
            {
                "request": request,
                "error": "Username atau password salah!",
                "warning": None,
                "info": None,
                "reason": None,
                "next": next
            },
            status_code=400
        )

    token = create_access_token({"sub": user.id, "role": user.role})
    
    # Determine redirect URL based on safe 'next' param or role default
    if next and next.startswith("/") and not next.startswith("//") and not next.startswith("/auth/"):
        redirect_url = next
    elif user.role == "admin":
        redirect_url = "/admin/dashboard"
    elif user.role == "dosen":
        redirect_url = "/lecturer/dashboard"
    else:
        redirect_url = "/student/dashboard"

    is_https = request.url.scheme == "https" or request.headers.get("x-forwarded-proto") == "https"
    redirect_response = RedirectResponse(url=redirect_url, status_code=302)
    redirect_response.set_cookie(
        key="access_token",
        value=token,
        httponly=True,
        secure=is_https,
        samesite="lax",
        max_age=86400
    )
    return redirect_response

@router.get("/logout")
async def logout():
    response = RedirectResponse(url="/auth/login", status_code=302)
    response.delete_cookie(key="access_token", httponly=True, samesite="lax")
    return response
