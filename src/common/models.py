"""
Pydantic v2 request/response models.
"""
from datetime import datetime, timezone
from typing import Literal
from pydantic import BaseModel, EmailStr, field_validator
import uuid


def utcnow() -> str:
    return datetime.now(timezone.utc).isoformat()


def new_id() -> str:
    return str(uuid.uuid4())


# ── Auth ─────────────────────────────────────────────────────────────────────

class RegisterRequest(BaseModel):
    email: EmailStr
    password: str
    name: str

    @field_validator("password")
    @classmethod
    def password_strength(cls, v: str) -> str:
        if len(v) < 8:
            raise ValueError("Password must be at least 8 characters.")
        return v


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


# ── Category ─────────────────────────────────────────────────────────────────

class CategoryCreate(BaseModel):
    name: str
    slug: str
    description: str = ""


class CategoryUpdate(BaseModel):
    name: str | None = None
    slug: str | None = None
    description: str | None = None


# ── Article ──────────────────────────────────────────────────────────────────

class ArticleCreate(BaseModel):
    title: str
    slug: str
    body: str
    category_id: str
    status: Literal["draft", "published"] = "draft"
    tags: list[str] = []


class ArticleUpdate(BaseModel):
    title: str | None = None
    slug: str | None = None
    body: str | None = None
    category_id: str | None = None
    status: Literal["draft", "published"] | None = None
    tags: list[str] | None = None
