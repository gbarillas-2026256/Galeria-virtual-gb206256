"""Almacenamiento de imágenes.

- STORAGE_BACKEND=local: guarda en backend/uploads/ y sirve /uploads/... (desarrollo/tests).
- STORAGE_BACKEND=s3: sube a un bucket S3-compatible y devuelve su URL pública
  (Supabase Storage, Cloudflare R2 o AWS S3). En producción se usa este porque
  el disco de los hostings gratuitos es efímero.
"""
import logging
import secrets
import threading
from pathlib import Path

from .config import settings

logger = logging.getLogger(__name__)


class StorageError(RuntimeError):
    """El almacenamiento externo (S3) no respondió o rechazó la operación."""


UPLOAD_ROOT = Path(settings.upload_dir).resolve()
URL_PREFIX = "/uploads"
SUBDIRS = ("obras", "avatars")
IS_LOCAL = settings.storage_backend == "local"

CONTENT_TYPES = {
    ".webp": "image/webp",
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
    ".png": "image/png",
}

if IS_LOCAL:
    for _sub in SUBDIRS:
        (UPLOAD_ROOT / _sub).mkdir(parents=True, exist_ok=True)

_client = None
_client_lock = threading.Lock()


def random_name() -> str:
    return secrets.token_hex(8)


def _s3_client():
    """Cliente boto3 perezoso (solo se importa/crea si STORAGE_BACKEND=s3)."""
    global _client
    if _client is None:
        with _client_lock:
            if _client is None:
                import boto3
                from botocore.config import Config

                _client = boto3.client(
                    "s3",
                    endpoint_url=settings.s3_endpoint,
                    region_name=settings.s3_region,
                    aws_access_key_id=settings.s3_access_key_id,
                    aws_secret_access_key=settings.s3_secret_access_key,
                    # Supabase Storage y R2 funcionan con path-style; Supabase lo exige.
                    config=Config(
                        signature_version="s3v4",
                        s3={"addressing_style": "path"},
                        # Sin esto boto3 espera hasta 60 s por intento y reintenta: una caída del bucket
                        # dejaría colgado el único proceso del servicio gratuito.
                        connect_timeout=5,
                        read_timeout=20,
                        retries={"total_max_attempts": 3, "mode": "standard"},
                    ),
                )
    return _client


def _public_base() -> str:
    return (settings.s3_public_base_url or "").rstrip("/") + "/"


def save_bytes(subdir: str, filename: str, data: bytes) -> str:
    """Guarda el archivo y devuelve su URL pública (relativa en local, absoluta en s3)."""
    if subdir not in SUBDIRS:
        raise ValueError("subdirectorio no permitido")
    if not IS_LOCAL:
        key = f"{subdir}/{filename}"
        try:
            _s3_client().put_object(
                Bucket=settings.s3_bucket,
                Key=key,
                Body=data,
                ContentType=CONTENT_TYPES.get(Path(filename).suffix.lower(), "application/octet-stream"),
                CacheControl="public, max-age=31536000, immutable",
            )
        except Exception as exc:  # BotoCoreError, ClientError, timeouts...
            logger.error("No se pudo subir %s al bucket: %s", key, exc)
            raise StorageError(f"No se pudo guardar {key}") from exc
        return _public_base() + key
    (UPLOAD_ROOT / subdir / filename).write_bytes(data)
    return f"{URL_PREFIX}/{subdir}/{filename}"


def delete(url: str | None) -> None:
    """Borra un archivo propio. Ignora URLs externas y rutas fuera de uploads/."""
    if not url:
        return
    if not IS_LOCAL:
        base = _public_base()
        if not url.startswith(base):
            return
        key = url[len(base) :]
        try:
            _s3_client().delete_object(Bucket=settings.s3_bucket, Key=key)
        except Exception:  # un fallo de limpieza no debe romper la petición ya guardada
            logger.warning("No se pudo borrar %s del bucket", url, exc_info=True)
        return
    if not url.startswith(URL_PREFIX + "/"):
        return
    target = (UPLOAD_ROOT / url[len(URL_PREFIX) + 1 :]).resolve()
    if UPLOAD_ROOT in target.parents and target.is_file():
        target.unlink(missing_ok=True)


def delete_many(urls) -> None:
    """Borra varios archivos propios (ignora vacíos). Pensado para llamarse en un hilo aparte."""
    for url in urls:
        delete(url)
