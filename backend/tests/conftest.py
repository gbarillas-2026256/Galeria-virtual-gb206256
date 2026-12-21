import io
import os
import shutil
import tempfile
from pathlib import Path

import pytest
from sqlalchemy.engine import make_url



def assert_safe_test_db(url: str) -> None:
    """La suite hace drop_all/create_all en cada prueba: solo se permite en bases de PRUEBAS.

    Evita borrar por accidente la base de producción si alguien pega su DATABASE_URL en
    TEST_DATABASE_URL. Exige que el nombre de la base contenga "test".
    """
    name = make_url(url).database or ""
    if "test" not in name.lower():
        pytest.exit(
            f"TEST_DATABASE_URL apunta a la base '{name}': la suite BORRA y recrea las tablas. "
            "Usa una base de pruebas cuyo nombre contenga 'test' (p. ej. galeria_test).",
            returncode=2,
        )


# La configuración se fija ANTES de importar la app (usa una base y una carpeta temporales).
# TEST_DATABASE_URL permite correr la suite contra PostgreSQL real (solo bases con "test" en el nombre).
if os.environ.get("TEST_DATABASE_URL"):
    assert_safe_test_db(os.environ["TEST_DATABASE_URL"])
TMP = Path(tempfile.mkdtemp(prefix="galeria_test_"))
os.environ.update(
    DATABASE_URL=os.environ.get("TEST_DATABASE_URL") or f"sqlite:///{TMP}/test.db",
    SECRET_KEY="k" * 48,
    UPLOAD_DIR=str(TMP / "uploads"),
    RATE_LIMIT_ENABLED="false",
    ALLOWED_ORIGINS="http://localhost:5173,https://front.example.org",
)

from fastapi.testclient import TestClient  # noqa: E402
from PIL import Image  # noqa: E402
from sqlalchemy import select  # noqa: E402

from app import storage  # noqa: E402
from app.db import Base, SessionLocal, engine  # noqa: E402
from app.main import app  # noqa: E402
from app.models import Usuario  # noqa: E402


@pytest.fixture(autouse=True)
def clean_state():
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    for sub in storage.SUBDIRS:
        d = storage.UPLOAD_ROOT / sub
        shutil.rmtree(d, ignore_errors=True)
        d.mkdir(parents=True)
    yield


@pytest.fixture
def client():
    return TestClient(app)


def img_bytes(fmt="PNG", size=(800, 600), color=(200, 30, 30), exif=None) -> bytes:
    buf = io.BytesIO()
    kwargs = {"exif": exif} if exif is not None else {}
    Image.new("RGB", size, color).save(buf, fmt, **kwargs)
    return buf.getvalue()


def file_path(url: str) -> Path:
    return storage.UPLOAD_ROOT / url[len(storage.URL_PREFIX) + 1 :]


def register(client, email="ana@correo.com", nombre="Ana Pérez", password="clave-segura-1"):
    r = client.post("/api/auth/register", json={"email": email, "password": password, "nombre": nombre})
    assert r.status_code == 201, r.text
    return {"Authorization": f"Bearer {r.json()['access_token']}"}


def make_admin(email):
    with SessionLocal() as db:
        u = db.scalar(select(Usuario).where(Usuario.email == email))
        u.rol = "admin"
        db.commit()


def admin_headers(client, email="admin@correo.com"):
    h = register(client, email, "Admin")
    make_admin(email)
    return h


def upload(client, headers, titulo="Obra de prueba", tipo="fuego", img=None, filename="x.png", **extra):
    data = {"titulo_es": titulo, "tecnica_es": "Óleo sobre lienzo", "tipo": tipo, **extra}
    files = {"imagen": (filename, img if img is not None else img_bytes(), "image/png")}
    return client.post("/api/artworks", data=data, files=files, headers=headers)


def approve(client, admin, ref, aprobada=True, **body):
    return client.patch(f"/api/admin/artworks/{ref}/approve", json={"aprobada": aprobada, **body}, headers=admin)
