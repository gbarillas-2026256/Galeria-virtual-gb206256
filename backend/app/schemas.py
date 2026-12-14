"""Esquemas Pydantic v2: entrada (JSON / formularios) y salida."""
import json
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, EmailStr, Field, field_validator, model_validator

Tipo = Literal["fuego", "agua", "electrico", "planta", "acero", "espectro"]
Estado = Literal["pendiente", "aprobada", "rechazada", "borrada"]
Rol = Literal["usuario", "artista", "admin"]


def _check_url(v: str | None) -> str | None:
    """Solo http(s): evita enlaces javascript: que serían XSS si el frontend los pone en un href."""
    if v is None:
        return v
    v = v.strip()
    if not v:
        return None
    if len(v) > 300 or not v.lower().startswith(("http://", "https://")):
        raise ValueError("Debe ser una URL http(s) de hasta 300 caracteres")
    return v


# ───────────── Entrada: autenticación y perfil ─────────────
class RegisterIn(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8, max_length=64)
    nombre: str = Field(min_length=1, max_length=80)

    @field_validator("nombre")
    @classmethod
    def _nombre(cls, v: str) -> str:
        v = v.strip()
        if not v:
            raise ValueError("El nombre no puede estar vacío")
        return v

    @field_validator("password")
    @classmethod
    def _bcrypt_limit(cls, v: str) -> str:
        if len(v.encode("utf-8")) > 72:  # bcrypt solo lee los primeros 72 bytes
            raise ValueError("La contraseña es demasiado larga")
        return v


class LoginIn(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=128)


class SocialLink(BaseModel):
    label: str = Field(min_length=1, max_length=40)
    url: str

    @field_validator("url")
    @classmethod
    def _url(cls, v: str) -> str:
        checked = _check_url(v)
        if checked is None:
            raise ValueError("URL obligatoria")
        return checked


class ProfileUpdate(BaseModel):
    bio_es: str | None = Field(None, max_length=1500)
    bio_en: str | None = Field(None, max_length=1500)
    ubicacion_es: str | None = Field(None, max_length=120)
    ubicacion_en: str | None = Field(None, max_length=120)
    instagram: str | None = None
    redes_sociales: list[SocialLink] | None = Field(None, max_length=10)

    @field_validator("instagram")
    @classmethod
    def _instagram(cls, v: str | None) -> str | None:
        return _check_url(v)


# ───────────── Entrada: formularios de obras (multipart) ─────────────
class _FormBase(BaseModel):
    @model_validator(mode="before")
    @classmethod
    def _blank_to_none(cls, data):
        # Los formularios del navegador mandan "" para los campos vacíos.
        if isinstance(data, dict):
            return {k: ((v.strip() or None) if isinstance(v, str) else v) for k, v in data.items()}
        return data


class ArtworkFields(_FormBase):
    titulo_es: str | None = Field(None, max_length=200)
    titulo_en: str | None = Field(None, max_length=200)
    descripcion_es: str | None = Field(None, max_length=3000)
    descripcion_en: str | None = Field(None, max_length=3000)
    tecnica_es: str | None = Field(None, max_length=120)
    tecnica_en: str | None = Field(None, max_length=120)
    origen_es: str | None = Field(None, max_length=200)
    origen_en: str | None = Field(None, max_length=200)
    creditos_es: str | None = Field(None, max_length=300)
    creditos_en: str | None = Field(None, max_length=300)
    ano: int | None = Field(None, ge=1900, le=2100)
    medidas: str | None = Field(None, max_length=80)
    referencias: str | None = None  # JSON ["a","b"] o una por línea
    instagram_url: str | None = None
    tipo: Tipo | None = None
    # Solo PUT: nombres de campos a vaciar, separados por coma. Un campo de formulario vacío ("")
    # nunca llega al servidor (FastAPI lo descarta), así que vaciar requiere pedirlo explícitamente.
    limpiar: str | None = None

    @field_validator("instagram_url")
    @classmethod
    def _instagram_url(cls, v: str | None) -> str | None:
        return _check_url(v)


class ArtworkCreateForm(ArtworkFields):
    titulo_es: str = Field(max_length=200)
    tecnica_es: str = Field(max_length=120)
    tipo: Tipo


def parse_referencias(raw: str | None) -> list[str]:
    if not raw:
        return []
    items: list = []
    try:
        loaded = json.loads(raw)
        items = loaded if isinstance(loaded, list) else [loaded]
    except json.JSONDecodeError:
        items = raw.splitlines()
    out = [str(i).strip() for i in items if str(i).strip()]
    if len(out) > 20 or any(len(i) > 120 for i in out):
        raise ValueError("Máximo 20 referencias de 120 caracteres")
    return out


# ───────────── Entrada: admin y progreso ─────────────
class ApproveIn(BaseModel):
    aprobada: bool
    motivo_rechazo: str | None = Field(None, max_length=500)


class FeatureIn(BaseModel):
    destacada: bool


class AdminUserUpdate(BaseModel):
    rol: Rol | None = None
    activo: bool | None = None


class SeenBulkIn(BaseModel):
    ids: list[int | str] = Field(max_length=500)  # ids numéricos o slugs (el frontend guarda slugs)


# ───────────── Salida ─────────────
class Bilingue(BaseModel):
    es: str | None = None
    en: str | None = None


class ArtistRef(BaseModel):
    slug: str
    nombre: str
    avatar_url: str | None = None


class ArtworkOut(BaseModel):
    id: int
    slug: str
    numero: int | None
    titulo: Bilingue
    descripcion: Bilingue
    tecnica: Bilingue
    origen: Bilingue
    creditos: Bilingue
    ano: int | None
    medidas: str | None
    tipo: Tipo
    referencias: list[str]
    instagram_url: str | None
    imagen_url: str
    miniatura_url: str | None
    artista: ArtistRef
    destacada: bool
    vistas: int
    estado: Estado
    motivo_rechazo: str | None = None
    creado_en: datetime


class ArtistOut(ArtistRef):
    id: int
    bio: Bilingue
    ubicacion: Bilingue
    instagram: str | None
    redes_sociales: list[SocialLink]
    obras_total: int


class UserOut(BaseModel):
    id: int
    email: str
    slug: str
    nombre: str
    rol: Rol
    activo: bool
    avatar_url: str | None
    bio: Bilingue
    ubicacion: Bilingue
    instagram: str | None
    redes_sociales: list[SocialLink]
    creado_en: datetime


class AdminUserOut(UserOut):
    obras_total: int


class AuthOut(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserOut
