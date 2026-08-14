from __future__ import annotations

import os
from datetime import datetime
from shutil import copy2
from uuid import uuid4

from passlib.context import CryptContext
from sqlalchemy import Boolean, DateTime, ForeignKey, Integer, String, create_engine, select
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship, sessionmaker

DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:////data/app.db")
engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

DEMO_DISPLAY_NAMES = {
    "admin": "Admin",
    "zhangsan": "Zhang San",
    "lisi": "Li Si",
}


class Base(DeclarativeBase):
    pass


class User(Base):
    __tablename__ = "users"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    username: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    display_name: Mapped[str] = mapped_column(String(128))
    password_hash: Mapped[str] = mapped_column(String(255))
    role: Mapped[str] = mapped_column(String(32), default="user")
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    files: Mapped[list["FileDoc"]] = relationship(back_populates="owner")


class FileDoc(Base):
    __tablename__ = "files"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    title: Mapped[str] = mapped_column(String(255))
    filename: Mapped[str] = mapped_column(String(255))
    stored_name: Mapped[str] = mapped_column(String(255), unique=True)
    owner_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    version: Mapped[int] = mapped_column(Integer, default=1)
    owner: Mapped[User] = relationship(back_populates="files")


def hash_password(password: str) -> str:
    return pwd_context.hash(password)


def verify_password(password: str, password_hash: str) -> bool:
    return pwd_context.verify(password, password_hash)


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def _normalize_demo_labels(db) -> None:
    for username, display_name in DEMO_DISPLAY_NAMES.items():
        user = db.scalar(select(User).where(User.username == username))
        if user and user.display_name != display_name:
            user.display_name = display_name
    for doc in db.scalars(select(FileDoc)).all():
        if doc.title in ("欢迎使用.docx", "欢迎使用") or doc.filename == "欢迎使用.docx":
            doc.title = "Welcome.docx"
            doc.filename = "Welcome.docx"
    db.commit()


def init_db_and_seed(files_dir: str, seed_dir: str) -> None:
    os.makedirs(files_dir, exist_ok=True)
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        if db.scalar(select(User).limit(1)):
            _normalize_demo_labels(db)
            return

        users = [
            User(username="admin", display_name=DEMO_DISPLAY_NAMES["admin"], password_hash=hash_password("Admin@2026"), role="admin"),
            User(username="zhangsan", display_name=DEMO_DISPLAY_NAMES["zhangsan"], password_hash=hash_password("Zhang@2026"), role="user"),
            User(username="lisi", display_name=DEMO_DISPLAY_NAMES["lisi"], password_hash=hash_password("Lisi@2026!"), role="user"),
        ]
        db.add_all(users)
        db.flush()

        seed_src = os.path.join(seed_dir, "welcome.docx")
        stored = f"{uuid4().hex}.docx"
        dest = os.path.join(files_dir, stored)
        if os.path.exists(seed_src):
            copy2(seed_src, dest)
        else:
            from docx import Document
            doc = Document()
            doc.add_heading("Welcome to Document Management Service", level=1)
            doc.add_paragraph("Shared sample document for Admin / Zhang San / Li Si.")
            doc.save(dest)

        db.add(FileDoc(title="Welcome.docx", filename="Welcome.docx", stored_name=stored, owner_id=users[0].id))
        db.commit()
    finally:
        db.close()
