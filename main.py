import os
import asyncio
from contextlib import asynccontextmanager
from fastapi import FastAPI, Request, HTTPException
from fastapi.responses import RedirectResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from app.database import init_db
from app.seed import seed_data
from app.routers import auth_router, admin_router, lecturer_router, student_router


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Inisialisasi tabel database dan seed data awal
    try:
        await seed_data()
    except Exception as e:
        print(f"[Lifespan Init Warning] {e}")

    # Memuat model IndoBERT
    try:
        from app.services.essay_scorer import init_embedding_model
        print("\n" + "="*60, flush=True)
        print("[Startup] Memuat model IndoBERT ke memori (blocking startup)...", flush=True)
        await asyncio.to_thread(init_embedding_model)
        print("[Startup] IndoBERT model 100% siap di memori. Server siap menerima HTTP requests!", flush=True)
        print("="*60 + "\n", flush=True)
    except BaseException as e:
        print(f"[Startup] Gagal memuat IndoBERT model: {e}\n", flush=True)

    yield


# Konfigurasi Keamanan Dokumentasi API (Swagger / ReDoc)
# Di lingkungan produksi, nonaktifkan dokumentasi otomatis untuk mencegah Information Disclosure (Reconnaissance).
ENABLE_DOCS = os.getenv("ENABLE_DOCS", "false").lower() in ("true", "1", "yes")

app = FastAPI(
    title="CogniRetain LMS — Make It Stick",
    description="Sistem Pembelajaran Berbasis Natural Language Processing (NLP) dengan Prinsip Make It Stick",
    version="2.0.0",
    lifespan=lifespan,
    docs_url="/docs" if ENABLE_DOCS else None,
    redoc_url="/redoc" if ENABLE_DOCS else None,
    openapi_url="/openapi.json" if ENABLE_DOCS else None
)

# Memastikan direktori penyimpanan fisik ada
os.makedirs("app/static", exist_ok=True)
os.makedirs("storage/uploads/avatars", exist_ok=True)
os.makedirs("storage/uploads/images", exist_ok=True)
os.makedirs("storage/submissions", exist_ok=True)
os.makedirs("storage/staging/questions", exist_ok=True)

# Mount Static Files & Public Upload Storage
app.mount("/static", StaticFiles(directory="app/static"), name="static")
app.mount("/storage/uploads", StaticFiles(directory="storage/uploads"), name="uploads")

import urllib.parse
from starlette.exceptions import HTTPException as StarletteHTTPException
from fastapi.exception_handlers import http_exception_handler as default_http_exception_handler

# Include Application Routers
app.include_router(auth_router.router)
app.include_router(admin_router.router)
app.include_router(lecturer_router.router)
app.include_router(student_router.router)


@app.exception_handler(StarletteHTTPException)
@app.exception_handler(HTTPException)
async def custom_http_exception_handler(request: Request, exc: StarletteHTTPException):
    if exc.status_code == 401:
        accept = request.headers.get("accept", "")
        # If client explicitly wants JSON only (and not html), return JSON response
        if "application/json" in accept and "text/html" not in accept:
            return JSONResponse(
                status_code=401,
                content={"detail": exc.detail or "Unauthorized"}
            )

        reason = exc.detail if exc.detail in ["session_expired", "login_required", "access_denied"] else getattr(request.state, "auth_reason", "login_required")
        if not reason or reason not in ["session_expired", "login_required", "access_denied"]:
            reason = "login_required"

        next_url = request.url.path
        if request.url.query:
            next_url += f"?{request.url.query}"

        if next_url.startswith("/auth"):
            next_url = ""

        login_url = f"/auth/login?reason={reason}"
        if next_url:
            login_url += f"&next={urllib.parse.quote(next_url)}"

        response = RedirectResponse(url=login_url, status_code=302)
        if reason == "session_expired":
            response.delete_cookie("access_token")
        return response

    if exc.status_code == 403:
        accept = request.headers.get("accept", "")
        if "application/json" in accept and "text/html" not in accept:
            return JSONResponse(
                status_code=403,
                content={"detail": exc.detail or "Forbidden"}
            )
        login_url = "/auth/login?reason=access_denied"
        return RedirectResponse(url=login_url, status_code=302)

    if exc.status_code == 405:
        accept = request.headers.get("accept", "")
        if "application/json" in accept and "text/html" not in accept:
            return JSONResponse(
                status_code=405,
                content={"detail": exc.detail or "Method Not Allowed"}
            )
        # Browser request on unsupported method (e.g. reload after post): redirect to student dashboard
        return RedirectResponse(url="/student/dashboard", status_code=303)

    return await default_http_exception_handler(request, exc)


@app.exception_handler(Exception)
async def unhandled_exception_handler(request: Request, exc: Exception):
    import traceback
    print(f"\n[UNHANDLED 500 EXCEPTION] {request.method} {request.url.path}: {exc}", flush=True)
    traceback.print_exc()
    accept = request.headers.get("accept", "")
    if "application/json" in accept and "text/html" not in accept:
        return JSONResponse(
            status_code=500,
            content={"detail": f"Terjadi kesalahan server internal: {str(exc)}"}
        )
    from fastapi.responses import HTMLResponse
    html_content = f"""
    <!DOCTYPE html>
    <html lang="id">
    <head><meta charset="utf-8"><title>500 Internal Server Error</title>
    <style>
      body {{ font-family: system-ui, sans-serif; background: #0f172a; color: #f8fafc; padding: 40px; display: flex; justify-content: center; align-items: center; min-height: 80vh; }}
      .card {{ background: #1e293b; padding: 32px; border-radius: 12px; border: 1px solid #334155; max-width: 600px; box-shadow: 0 10px 25px rgba(0,0,0,0.4); }}
      h2 {{ color: #f43f5e; margin-top: 0; }}
      pre {{ background: #090d16; padding: 12px; border-radius: 6px; overflow-x: auto; color: #cbd5e1; font-size: 13px; font-family: monospace; }}
      a {{ color: #6366f1; text-decoration: none; font-weight: 600; display: inline-block; margin-top: 12px; }}
    </style></head>
    <body>
    <div class="card">
        <h2>Terjadi Kesalahan Server (500)</h2>
        <p>Sistem mengalami kendala saat memproses permintaan ini:</p>
        <pre>{str(exc)}</pre>
        <a href="/">&larr; Kembali ke Beranda / Login</a>
    </div>
    </body></html>
    """
    return HTMLResponse(content=html_content, status_code=500)


@app.get("/")
async def root():
    return RedirectResponse(url="/auth/login", status_code=302)


if __name__ == "__main__":
    import uvicorn
    # Mengaktifkan reload=True untuk auto-reload instan setiap kali berkas kode diubah
    uvicorn.run("main:app", host="127.0.0.1", port=8000, reload=True)