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


# ───────────── Robustez de S3 (2.5) ─────────────
class FailingS3(FakeS3):
    """Acepta los primeros `ok` put_object y falla desde ahí (simula caída del bucket)."""

    def __init__(self, ok=0):
        super().__init__()
        self.ok = ok

    def put_object(self, **kw):
        if len(self.puts) >= self.ok:
            raise ConnectionError("bucket caído")
        super().put_object(**kw)


def _use_s3(monkeypatch, client):
    monkeypatch.setattr(storage, "IS_LOCAL", False)
    monkeypatch.setattr(storage, "_client", client)
    monkeypatch.setattr(settings, "s3_bucket", "galeria")
    monkeypatch.setattr(settings, "s3_public_base_url", "https://proj.supabase.co/storage/v1/object/public/galeria")


def test_s3_failure_becomes_storage_error(monkeypatch):
    _use_s3(monkeypatch, FailingS3(ok=0))
    with pytest.raises(storage.StorageError):
        storage.save_bytes("obras", "x.webp", b"datos")


def test_thumbnail_failure_does_not_leave_orphan_main_image(monkeypatch):
    from app.services.images import process_artwork_image
    from conftest import img_bytes

    fake = FailingS3(ok=1)  # la imagen principal sube; la miniatura falla
    _use_s3(monkeypatch, fake)
    with pytest.raises(storage.StorageError):
        process_artwork_image(img_bytes())
    assert len(fake.puts) == 1
    assert [d["Key"] for d in fake.deletes] == [fake.puts[0]["Key"]]  # la principal se limpió


def test_api_returns_503_and_saves_nothing_when_bucket_is_down(client, monkeypatch):
    from conftest import register, upload

    h = register(client)
    _use_s3(monkeypatch, FailingS3(ok=0))
    r = upload(client, h)
    assert r.status_code == 503 and "no disponible" in r.json()["detail"]
    monkeypatch.undo()  # vuelve el almacenamiento local para poder consultar
    assert client.get("/api/me/artworks", headers=h).json() == []  # no quedó registro en la base


def test_s3_client_has_bounded_timeouts_and_path_style(monkeypatch):
    monkeypatch.setattr(storage, "_client", None)
    monkeypatch.setattr(settings, "s3_endpoint", "https://proj.supabase.co/storage/v1/s3")
    monkeypatch.setattr(settings, "s3_access_key_id", "id")
    monkeypatch.setattr(settings, "s3_secret_access_key", "secret")
    cfg = storage._s3_client().meta.config
    assert cfg.connect_timeout == 5 and cfg.read_timeout == 20
    assert cfg.retries["total_max_attempts"] == 3 and cfg.s3["addressing_style"] == "path"
    monkeypatch.setattr(storage, "_client", None)  # no dejar un cliente con credenciales falsas


def test_delete_many_ignores_empty_values(monkeypatch):
    fake = FakeS3()
    _use_s3(monkeypatch, fake)
    storage.delete_many([None, "", "https://proj.supabase.co/storage/v1/object/public/galeria/obras/a.webp"])
    assert [d["Key"] for d in fake.deletes] == ["obras/a.webp"]


# ───────────── Pool, admin y guarda de la suite ─────────────
def test_pool_settings_have_safe_defaults_and_limits():
    s = Settings(database_url="postgresql://u:p@h:5432/db", **BASE)
    assert (s.db_pool_size, s.db_max_overflow) == (5, 2)
    with pytest.raises(ValidationError):
        Settings(database_url="postgresql://u:p@h:5432/db", db_pool_size=0, **BASE)


def test_create_admin_reset_password(client, monkeypatch):
    from scripts import create_admin

    monkeypatch.setattr(sys, "argv", ["create_admin", "--email", "jefe2@correo.com", "--nombre", "Jefe"])
    monkeypatch.setenv("ADMIN_PASSWORD", "clave-vieja-123")
    assert create_admin.main() == 0
    monkeypatch.setenv("ADMIN_PASSWORD", "clave-nueva-456")
    monkeypatch.setattr(sys, "argv", ["create_admin", "--email", "jefe2@correo.com", "--reset-password"])
    assert create_admin.main() == 0
    login = lambda pwd: client.post("/api/auth/login", json={"email": "jefe2@correo.com", "password": pwd}).status_code
    assert login("clave-nueva-456") == 200 and login("clave-vieja-123") == 401


def test_destructive_test_db_guard():
    from conftest import assert_safe_test_db

    assert_safe_test_db("postgresql://u:p@h:5432/galeria_test")  # no lanza
    assert_safe_test_db("sqlite:////tmp/galeria_test_x/test.db")
    for prod in ("postgresql://u:p@h:5432/postgres", "postgresql://u:p@h:5432/galeria"):
        with pytest.raises(BaseException) as exc:  # pytest.exit lanza Exit (BaseException)
            assert_safe_test_db(prod)
        assert "BORRA" in str(exc.value)


def test_config_errors_never_echo_secret_values():
    with pytest.raises(ValidationError) as exc:
        Settings(
            database_url="postgresql://postgres.ref:ClaveSuperSecreta99@host:5432/postgres",
            secret_key="corta",
            storage_backend="s3",
            s3_access_key_id="AKIAQUIENSABE",
            _env_file=None,
        )
    text = str(exc.value)
    assert "ClaveSuperSecreta99" not in text and "AKIAQUIENSABE" not in text and "input_value" not in text
