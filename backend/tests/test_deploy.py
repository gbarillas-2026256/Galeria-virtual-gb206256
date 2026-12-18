import sys

import pytest
from pydantic import ValidationError
from sqlalchemy import select
from sqlalchemy.dialects import postgresql
from sqlalchemy.schema import CreateTable

from app import storage
from app.config import Settings, settings
from app.db import SessionLocal
from app.models import Obra, Usuario

BASE = {"secret_key": "k" * 32, "_env_file": None}


def test_database_url_normalized_to_psycopg3():
    assert Settings(database_url="postgresql://u:p@h:5432/db", **BASE).sqlalchemy_url == (
        "postgresql+psycopg://u:p@h:5432/db"
    )
    assert Settings(database_url="postgres://u:p@h:5432/db", **BASE).sqlalchemy_url == (
        "postgresql+psycopg://u:p@h:5432/db"
    )
    assert Settings(database_url="sqlite:///./x.db", **BASE).sqlalchemy_url == "sqlite:///./x.db"


def test_boolean_and_json_defaults_compile_for_postgres():
    ddl_u = str(CreateTable(Usuario.__table__).compile(dialect=postgresql.dialect()))
    ddl_o = str(CreateTable(Obra.__table__).compile(dialect=postgresql.dialect()))
    assert "activo BOOLEAN DEFAULT true" in ddl_u
    assert "destacada BOOLEAN DEFAULT false" in ddl_o
    assert "BOOLEAN DEFAULT '1'" not in ddl_u and "BOOLEAN DEFAULT '0'" not in ddl_o
    assert "DEFAULT '[]'" in ddl_u and "DEFAULT '[]'" in ddl_o


def test_s3_settings_require_credentials():
    with pytest.raises(ValidationError):
        Settings(database_url="sqlite:///./x.db", storage_backend="s3", **BASE)
    s = Settings(
        database_url="sqlite:///./x.db",
        storage_backend="s3",
        s3_endpoint="https://proj.supabase.co/storage/v1/s3",
        s3_bucket="galeria",
        s3_access_key_id="id",
        s3_secret_access_key="secret",
        s3_public_base_url="https://proj.supabase.co/storage/v1/object/public/galeria",
        **BASE,
    )
    assert s.storage_backend == "s3"


class FakeS3:
    def __init__(self):
        self.puts, self.deletes = [], []

    def put_object(self, **kw):
        self.puts.append(kw)

    def delete_object(self, **kw):
        self.deletes.append(kw)


def test_s3_storage_saves_with_public_url_and_deletes(monkeypatch):
    fake = FakeS3()
    monkeypatch.setattr(storage, "IS_LOCAL", False)
    monkeypatch.setattr(storage, "_client", fake)
    monkeypatch.setattr(settings, "s3_bucket", "galeria")
    monkeypatch.setattr(
        settings, "s3_public_base_url", "https://proj.supabase.co/storage/v1/object/public/galeria/"
    )

    url = storage.save_bytes("obras", "abc.webp", b"datos")
    assert url == "https://proj.supabase.co/storage/v1/object/public/galeria/obras/abc.webp"
    put = fake.puts[0]
    assert put["Bucket"] == "galeria" and put["Key"] == "obras/abc.webp"
    assert put["ContentType"] == "image/webp" and put["Body"] == b"datos"

    storage.delete(url)
    assert fake.deletes == [{"Bucket": "galeria", "Key": "obras/abc.webp"}]
    storage.delete("https://otro.example.com/obras/x.webp")  # URL ajena: se ignora
    assert len(fake.deletes) == 1
    with pytest.raises(ValueError):
        storage.save_bytes("../etc", "x.webp", b"")


def test_create_admin_bootstrap_from_env(monkeypatch):
    from scripts import create_admin

    monkeypatch.setenv("ADMIN_PASSWORD", "clave-admin-123")
    monkeypatch.setattr(sys, "argv", ["create_admin", "--email", "jefe@correo.com", "--nombre", "Jefe"])
    assert create_admin.main() == 0
    with SessionLocal() as db:
        u = db.scalar(select(Usuario).where(Usuario.email == "jefe@correo.com"))
        assert u is not None and u.rol == "admin" and u.activo is True

    # Segunda ejecución sin contraseña (ya existe): solo promueve, no pide nada.
    monkeypatch.delenv("ADMIN_PASSWORD")
    monkeypatch.setattr(sys, "argv", ["create_admin", "--email", "jefe@correo.com"])
    assert create_admin.main() == 0
