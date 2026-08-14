from __future__ import annotations

import os
import shutil
from datetime import datetime
from pathlib import Path
from typing import Annotated
from uuid import uuid4

import httpx
from fastapi import Depends, FastAPI, File, Form, HTTPException, Request, UploadFile
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload
from starlette.middleware.sessions import SessionMiddleware

from .db import FileDoc, User, get_db, init_db_and_seed, verify_password
from .i18n import lang_options, make_translator, resolve_lang
from .onlyoffice import (
    build_editor_config,
    docs_api_script_url,
    public_app_base,
    public_docs_base,
)

BASE_DIR = Path(__file__).resolve().parent
FILES_DIR = os.getenv("FILES_DIR", "/data/files")
SEED_DIR = str((BASE_DIR.parent / "seed").resolve())
SESSION_SECRET = os.getenv("SESSION_SECRET", "dev-session")
ALLOWED_EXT = {".doc", ".docx", ".xls", ".xlsx", ".ppt", ".pptx", ".odt", ".ods", ".odp", ".csv", ".txt", ".rtf"}

app = FastAPI(title="Document Management Service")
app.add_middleware(SessionMiddleware, secret_key=SESSION_SECRET, max_age=60 * 60 * 12)
app.mount("/static", StaticFiles(directory=str(BASE_DIR / "static")), name="static")
templates = Jinja2Templates(directory=str(BASE_DIR / "templates"))


@app.on_event("startup")
def on_startup() -> None:
    init_db_and_seed(FILES_DIR, SEED_DIR)


def current_lang(request: Request) -> str:
    return resolve_lang(request.session.get("lang"))


def request_host(request: Request) -> str:
    return request.headers.get("host") or f"{os.getenv('HOST_IP', '127.0.0.1')}:{os.getenv('APP_PORT', '8080')}"


def template_ctx(request: Request, **extra):
    lang = current_lang(request)
    host = request_host(request)
    ctx = {
        "request": request,
        "lang": lang,
        "t": make_translator(lang),
        "lang_options": lang_options(),
        "portal_url": public_app_base(host),
        "docs_url": public_docs_base(host),
    }
    ctx.update(extra)
    return ctx


def current_user(request: Request, db: Session) -> User | None:
    uid = request.session.get("user_id")
    if not uid:
        return None
    return db.get(User, uid)


def rewrite_ds_download_url(url: str) -> str:
    host = os.getenv("HOST_IP", "127.0.0.1")
    port = os.getenv("DS_PORT", "80")
    candidates = [
        f"http://localhost:{port}", "http://localhost",
        f"http://127.0.0.1:{port}", "http://127.0.0.1",
        f"http://{host}:{port}", f"http://{host}",
    ]
    for prefix in candidates:
        if url.startswith(prefix):
            return "http://documentserver" + url[len(prefix):]
    return url


@app.post("/set-lang")
def set_lang(request: Request, lang: Annotated[str, Form()], next: Annotated[str, Form()] = "/"):
    request.session["lang"] = resolve_lang(lang)
    if not next.startswith("/"):
        next = "/"
    return RedirectResponse(next, status_code=302)


@app.get("/", response_class=HTMLResponse)
def home(request: Request, db: Annotated[Session, Depends(get_db)]):
    user = current_user(request, db)
    if not user:
        return RedirectResponse("/login", status_code=302)
    files = db.scalars(
        select(FileDoc).options(joinedload(FileDoc.owner)).order_by(FileDoc.updated_at.desc())
    ).unique().all()
    return templates.TemplateResponse("index.html", template_ctx(request, user=user, files=files))


@app.get("/login", response_class=HTMLResponse)
def login_page(request: Request, db: Annotated[Session, Depends(get_db)]):
    if current_user(request, db):
        return RedirectResponse("/", status_code=302)
    return templates.TemplateResponse("login.html", template_ctx(request, error=None))


@app.post("/login")
def login(request: Request, db: Annotated[Session, Depends(get_db)], username: Annotated[str, Form()], password: Annotated[str, Form()]):
    tr = make_translator(current_lang(request))
    user = db.scalar(select(User).where(User.username == username.strip()))
    if not user or not verify_password(password, user.password_hash):
        return templates.TemplateResponse("login.html", template_ctx(request, error=tr("login_error")), status_code=400)
    request.session["user_id"] = user.id
    return RedirectResponse("/", status_code=302)


@app.post("/logout")
def logout(request: Request):
    lang = request.session.get("lang")
    request.session.clear()
    if lang:
        request.session["lang"] = lang
    return RedirectResponse("/login", status_code=302)


@app.post("/upload")
async def upload(request: Request, db: Annotated[Session, Depends(get_db)], file: UploadFile = File(...)):
    tr = make_translator(current_lang(request))
    user = current_user(request, db)
    if not user:
        return RedirectResponse("/login", status_code=302)
    if not file.filename:
        raise HTTPException(400, tr("no_file_selected"))
    ext = Path(file.filename).suffix.lower()
    if ext not in ALLOWED_EXT:
        raise HTTPException(400, tr("unsupported_type", ext=ext))
    stored = f"{uuid4().hex}{ext}"
    dest = Path(FILES_DIR) / stored
    with dest.open("wb") as f:
        shutil.copyfileobj(file.file, f)
    db.add(FileDoc(title=file.filename, filename=file.filename, stored_name=stored, owner_id=user.id))
    db.commit()
    return RedirectResponse("/", status_code=302)


@app.get("/editor/{file_id}", response_class=HTMLResponse)
def editor(file_id: int, request: Request, db: Annotated[Session, Depends(get_db)]):
    tr = make_translator(current_lang(request))
    user = current_user(request, db)
    if not user:
        return RedirectResponse("/login", status_code=302)
    doc = db.get(FileDoc, file_id)
    if not doc:
        raise HTTPException(404, tr("file_missing"))
    lang = current_lang(request)
    config = build_editor_config(
        file_id=doc.id, title=doc.title, filename=doc.filename, version=doc.version,
        user_id=user.id, user_name=user.display_name, can_edit=True, lang=lang,
    )
    host = request_host(request)
    return templates.TemplateResponse(
        "editor.html",
        template_ctx(request, user=user, doc=doc, config=config, docs_api=docs_api_script_url(host)),
    )


@app.get("/api/files/{file_id}/download")
def download_file(file_id: int, db: Annotated[Session, Depends(get_db)]):
    doc = db.get(FileDoc, file_id)
    if not doc:
        raise HTTPException(404, "File not found")
    path = Path(FILES_DIR) / doc.stored_name
    if not path.exists():
        raise HTTPException(404, "Stored file missing")
    return FileResponse(path, filename=doc.filename)


@app.post("/api/onlyoffice/callback")
async def onlyoffice_callback(file_id: int, request: Request, db: Annotated[Session, Depends(get_db)]):
    body = await request.json()
    status = body.get("status")
    if status in (2, 6):
        url = body.get("url")
        if not url:
            return JSONResponse({"error": 1})
        doc = db.get(FileDoc, file_id)
        if not doc:
            return JSONResponse({"error": 1})
        download_url = rewrite_ds_download_url(url)
        async with httpx.AsyncClient(timeout=60.0) as client:
            resp = await client.get(download_url)
            resp.raise_for_status()
            (Path(FILES_DIR) / doc.stored_name).write_bytes(resp.content)
        doc.updated_at = datetime.utcnow()
        doc.version += 1
        db.commit()
    return JSONResponse({"error": 0})


@app.get("/health")
def health():
    return {"ok": True, "application": public_app_base(), "documentserver": public_docs_base(), "default_lang": resolve_lang(None)}
