from datetime import datetime, timezone

from sqlalchemy import (
    JSON, Boolean, CheckConstraint, DateTime, ForeignKey, Index, Integer, SmallInteger, String, Text,
    false, true,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.types import TypeDecorator

from .db import Base

ROLES = ("usuario", "artista", "admin")
TIPOS = ("fuego", "agua", "electrico", "planta", "acero", "espectro")
ESTADOS = ("pendiente", "aprobada", "rechazada", "borrada")


class UTCDateTime(TypeDecorator):
    """Guarda UTC sin zona y siempre devuelve datetimes con zona UTC (SQLite pierde la zona)."""

    impl = DateTime
    cache_ok = True

    def process_bind_param(self, value, dialect):
        if value is not None and value.tzinfo is not None:
            value = value.astimezone(timezone.utc).replace(tzinfo=None)
        return value

    def process_result_value(self, value, dialect):
        return value.replace(tzinfo=timezone.utc) if value is not None else None


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class Usuario(Base):
    __tablename__ = "usuarios"
    __table_args__ = (CheckConstraint("rol IN ('usuario','artista','admin')", name="ck_usuarios_rol"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True)
    slug: Mapped[str] = mapped_column(String(100), unique=True, index=True)
    nombre: Mapped[str] = mapped_column(String(80))
    password_hash: Mapped[str] = mapped_column(String(255))
    rol: Mapped[str] = mapped_column(String(20), default="usuario", server_default="usuario")
    activo: Mapped[bool] = mapped_column(Boolean, default=True, server_default=true())
    avatar_url: Mapped[str | None] = mapped_column(Text)
    bio_es: Mapped[str | None] = mapped_column(Text)
    bio_en: Mapped[str | None] = mapped_column(Text)
    ubicacion_es: Mapped[str | None] = mapped_column(Text)
    ubicacion_en: Mapped[str | None] = mapped_column(Text)
    instagram: Mapped[str | None] = mapped_column(Text)
    redes_sociales: Mapped[list] = mapped_column(JSON, default=list, server_default="[]")
    creado_en: Mapped[datetime] = mapped_column(UTCDateTime, default=utcnow)

    obras: Mapped[list["Obra"]] = relationship(back_populates="usuario")


class Obra(Base):
    __tablename__ = "obras"
    __table_args__ = (
        CheckConstraint("tipo IN ('fuego','agua','electrico','planta','acero','espectro')", name="ck_obras_tipo"),
        CheckConstraint("estado IN ('pendiente','aprobada','rechazada','borrada')", name="ck_obras_estado"),
        CheckConstraint("ano IS NULL OR (ano BETWEEN 1900 AND 2100)", name="ck_obras_ano"),
        Index("ix_obras_estado_destacada", "estado", "destacada"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    slug: Mapped[str] = mapped_column(String(120), unique=True, index=True)
    numero: Mapped[int | None] = mapped_column(Integer, unique=True)
    usuario_id: Mapped[int] = mapped_column(ForeignKey("usuarios.id", ondelete="RESTRICT"), index=True)
    titulo_es: Mapped[str] = mapped_column(Text)
    titulo_en: Mapped[str] = mapped_column(Text)
    descripcion_es: Mapped[str | None] = mapped_column(Text)
    descripcion_en: Mapped[str | None] = mapped_column(Text)
    tecnica_es: Mapped[str] = mapped_column(Text)
    tecnica_en: Mapped[str] = mapped_column(Text)
    origen_es: Mapped[str | None] = mapped_column(Text)
    origen_en: Mapped[str | None] = mapped_column(Text)
    creditos_es: Mapped[str | None] = mapped_column(Text)
    creditos_en: Mapped[str | None] = mapped_column(Text)
    ano: Mapped[int | None] = mapped_column(SmallInteger)
    medidas: Mapped[str | None] = mapped_column(Text)
    referencias: Mapped[list] = mapped_column(JSON, default=list, server_default="[]")
    instagram_url: Mapped[str | None] = mapped_column(Text)
    imagen_url: Mapped[str] = mapped_column(Text)
    miniatura_url: Mapped[str | None] = mapped_column(Text)
    tipo: Mapped[str] = mapped_column(String(20))
    estado: Mapped[str] = mapped_column(String(20), default="pendiente", server_default="pendiente")
    motivo_rechazo: Mapped[str | None] = mapped_column(Text)
    destacada: Mapped[bool] = mapped_column(Boolean, default=False, server_default=false())
    vistas: Mapped[int] = mapped_column(Integer, default=0, server_default="0")
    creado_en: Mapped[datetime] = mapped_column(UTCDateTime, default=utcnow)
    actualizado_en: Mapped[datetime] = mapped_column(UTCDateTime, default=utcnow, onupdate=utcnow)

    usuario: Mapped[Usuario] = relationship(back_populates="obras")


class ObraVista(Base):
    __tablename__ = "obras_vistas"

    usuario_id: Mapped[int] = mapped_column(ForeignKey("usuarios.id", ondelete="CASCADE"), primary_key=True)
    obra_id: Mapped[int] = mapped_column(ForeignKey("obras.id", ondelete="CASCADE"), primary_key=True)
    visto_en: Mapped[datetime] = mapped_column(UTCDateTime, default=utcnow)
