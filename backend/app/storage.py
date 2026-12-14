"""Almacenamiento local en backend/uploads/. Cambiar a Supabase/R2 = reemplazar esta clase."""
import secrets
from pathlib import Path

from .config import settings

UPLOAD_ROOT = Path(settings.upload_dir).resolve()
URL_PREFIX = "/uploads"
SUBDIRS = ("obras", "avatars")

for _sub in SUBDIRS:
    (UPLOAD_ROOT / _sub).mkdir(parents=True, exist_ok=True)


def random_name() -> str:
    return secrets.token_hex(8)


def save_bytes(subdir: str, filename: str, data: bytes) -> str:
    """Guarda el archivo y devuelve la URL pública relativa (/uploads/<subdir>/<filename>)."""
    if subdir not in SUBDIRS:
        raise ValueError("subdirectorio no permitido")
    (UPLOAD_ROOT / subdir / filename).write_bytes(data)
    return f"{URL_PREFIX}/{subdir}/{filename}"


def delete(url: str | None) -> None:
    """Borra un archivo propio. Ignora URLs externas y rutas fuera de uploads/."""
    if not url or not url.startswith(URL_PREFIX + "/"):
        return
    target = (UPLOAD_ROOT / url[len(URL_PREFIX) + 1 :]).resolve()
    if UPLOAD_ROOT in target.parents and target.is_file():
        target.unlink(missing_ok=True)
