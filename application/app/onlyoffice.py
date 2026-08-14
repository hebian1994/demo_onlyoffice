from __future__ import annotations

import os
from typing import Any

import jwt

JWT_SECRET = os.getenv("JWT_SECRET", "secret")
JWT_ALGORITHM = "HS256"


def _host_only(host_header: str | None) -> str | None:
    if not host_header:
        return None
    # "localhost:8080" / "192.168.x.x:8080" / "[::1]:8080"
    h = host_header.strip()
    if h.startswith("["):
        end = h.find("]")
        return h[1:end] if end > 0 else h
    return h.split(":", 1)[0]


def public_docs_base(request_host: str | None = None) -> str:
    """Browser-facing Document Server URL (must match how the user reaches this machine)."""
    host = _host_only(request_host) or os.getenv("HOST_IP", "127.0.0.1")
    port = os.getenv("DS_PORT", "80")
    if str(port) in ("80", ""):
        return f"http://{host}"
    return f"http://{host}:{port}"


def public_app_base(request_host: str | None = None) -> str:
    """Browser-facing Application URL."""
    if request_host:
        return f"http://{request_host}"
    host = os.getenv("HOST_IP", "127.0.0.1")
    port = os.getenv("APP_PORT", "8080")
    return f"http://{host}:{port}"


def internal_app_base() -> str:
    # Document Server reaches Application via Docker DNS
    return "http://application:8080"


def sign_config(payload: dict[str, Any]) -> str:
    return jwt.encode(payload, JWT_SECRET, algorithm=JWT_ALGORITHM)


def build_editor_config(
    *,
    file_id: int,
    title: str,
    filename: str,
    version: int,
    user_id: int,
    user_name: str,
    can_edit: bool,
    lang: str = "en",
) -> dict[str, Any]:
    ext = filename.rsplit(".", 1)[-1].lower()
    doc_type = {
        "doc": "word", "docx": "word", "odt": "word", "rtf": "word", "txt": "word",
        "xls": "cell", "xlsx": "cell", "ods": "cell", "csv": "cell",
        "ppt": "slide", "pptx": "slide", "odp": "slide",
    }.get(ext, "word")

    key = f"file-{file_id}-v{version}"
    document_url = f"{internal_app_base()}/api/files/{file_id}/download"
    callback_url = f"{internal_app_base()}/api/onlyoffice/callback?file_id={file_id}"

    config: dict[str, Any] = {
        "documentType": doc_type,
        "document": {
            "fileType": ext,
            "key": key,
            "title": title,
            "url": document_url,
            "permissions": {
                "edit": can_edit,
                "download": True,
                "print": True,
                "comment": True,
            },
        },
        "editorConfig": {
            "mode": "edit" if can_edit else "view",
            "lang": lang,
            "callbackUrl": callback_url,
            "user": {"id": str(user_id), "name": user_name},
            "customization": {
                "autosave": True,
                "forcesave": True,
                "compactHeader": False,
                "plugins": False,
            },
            "plugins": {
                "disable": ["asc.{9DC93CDB-B576-4F0C-B55E-FCC9C48DD007}"],
            },
        },
        "height": "100%",
        "width": "100%",
        "type": "desktop",
    }
    config["token"] = sign_config(config)
    return config


def docs_api_script_url(request_host: str | None = None) -> str:
    return f"{public_docs_base(request_host)}/web-apps/apps/api/documents/api.js"
