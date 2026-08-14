from __future__ import annotations

import os
from typing import Callable

SUPPORTED_LANGS = ("en", "zh-CN", "id")
DEFAULT_LANG = os.getenv("APP_LANG", "en")

_MESSAGES: dict[str, dict[str, str]] = {
    "en": {
        "app_name": "Document Management Service",
        "login_title": "Sign in · Document Management Service",
        "login_heading": "Document Management Service",
        "login_subtitle": "Online document editing with ONLYOFFICE",
        "username": "Username",
        "password": "Password",
        "sign_in": "Sign in",
        "login_error": "Invalid username or password",
        "demo_accounts": "Demo accounts:",
        "role_admin": "Admin",
        "library_title": "Document library · Document Management Service",
        "shared_library": "Document library",
        "intranet_hint": "Application: {portal} · Document Server: {docs}",
        "upload": "Upload",
        "choose_file": "Choose file",
        "no_file_chosen": "No file chosen",
        "col_name": "Name",
        "col_owner": "Owner",
        "col_updated": "Updated",
        "col_version": "Version",
        "open_edit": "Open",
        "empty_files": "No documents yet. Upload one to get started.",
        "logout": "Sign out",
        "back_library": "← Back to library",
        "edit_suffix": "Edit",
        "language": "Language",
        "unsupported_type": "Unsupported file type: {ext}",
        "file_missing": "File not found",
        "physical_missing": "Stored file missing",
        "no_file_selected": "No file selected",
        "not_logged_in": "Not signed in",
    },
    "zh-CN": {
        "app_name": "文档管理服务",
        "login_title": "登录 · 文档管理服务",
        "login_heading": "文档管理服务",
        "login_subtitle": "内网在线文档编辑（ONLYOFFICE）",
        "username": "用户名",
        "password": "密码",
        "sign_in": "登录",
        "login_error": "用户名或密码错误",
        "demo_accounts": "演示账号：",
        "role_admin": "管理员",
        "library_title": "文档库 · 文档管理服务",
        "shared_library": "文档库",
        "intranet_hint": "应用：{portal} · 文档服务器：{docs}",
        "upload": "上传",
        "choose_file": "选择文件",
        "no_file_chosen": "未选择任何文件",
        "col_name": "文件名",
        "col_owner": "所有者",
        "col_updated": "更新时间",
        "col_version": "版本",
        "open_edit": "打开",
        "empty_files": "暂无文档，请先上传。",
        "logout": "退出",
        "back_library": "← 返回文档库",
        "edit_suffix": "编辑",
        "language": "语言",
        "unsupported_type": "不支持的文件类型: {ext}",
        "file_missing": "文件不存在",
        "physical_missing": "物理文件缺失",
        "no_file_selected": "未选择文件",
        "not_logged_in": "未登录",
    },
    "id": {
        "app_name": "Layanan Manajemen Dokumen",
        "login_title": "Masuk · Layanan Manajemen Dokumen",
        "login_heading": "Layanan Manajemen Dokumen",
        "login_subtitle": "Edit dokumen daring dengan ONLYOFFICE",
        "username": "Nama pengguna",
        "password": "Kata sandi",
        "sign_in": "Masuk",
        "login_error": "Nama pengguna atau kata sandi salah",
        "demo_accounts": "Akun demo:",
        "role_admin": "Admin",
        "library_title": "Perpustakaan · Layanan Manajemen Dokumen",
        "shared_library": "Perpustakaan dokumen",
        "intranet_hint": "Aplikasi: {portal} · Document Server: {docs}",
        "upload": "Unggah",
        "choose_file": "Pilih file",
        "no_file_chosen": "Belum ada file dipilih",
        "col_name": "Nama",
        "col_owner": "Pemilik",
        "col_updated": "Diperbarui",
        "col_version": "Versi",
        "open_edit": "Buka",
        "empty_files": "Belum ada dokumen. Unggah untuk mulai.",
        "logout": "Keluar",
        "back_library": "← Kembali ke perpustakaan",
        "edit_suffix": "Edit",
        "language": "Bahasa",
        "unsupported_type": "Tipe file tidak didukung: {ext}",
        "file_missing": "File tidak ditemukan",
        "physical_missing": "File penyimpanan hilang",
        "no_file_selected": "Tidak ada file dipilih",
        "not_logged_in": "Belum masuk",
    },
}

_LANG_LABELS = {"en": "English", "zh-CN": "中文", "id": "Bahasa Indonesia"}


def normalize_lang(lang: str | None) -> str:
    if not lang:
        return DEFAULT_LANG if DEFAULT_LANG in SUPPORTED_LANGS else "en"
    if lang in SUPPORTED_LANGS:
        return lang
    aliases = {"zh": "zh-CN", "zh_CN": "zh-CN", "id-ID": "id", "en-US": "en"}
    return aliases.get(lang, "en")


def resolve_lang(session_lang: str | None = None) -> str:
    return normalize_lang(session_lang or DEFAULT_LANG)


def t(lang: str, key: str, **kwargs: str) -> str:
    lang = normalize_lang(lang)
    text = _MESSAGES.get(lang, _MESSAGES["en"]).get(key) or _MESSAGES["en"].get(key, key)
    return text.format(**kwargs) if kwargs else text


def make_translator(lang: str) -> Callable[..., str]:
    lang = normalize_lang(lang)

    def _t(key: str, **kwargs: str) -> str:
        return t(lang, key, **kwargs)

    return _t


def lang_options() -> list[tuple[str, str]]:
    return [(code, _LANG_LABELS[code]) for code in SUPPORTED_LANGS]
