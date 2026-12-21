"""Validación y procesamiento de imágenes subidas."""
import io

from fastapi import HTTPException, UploadFile
from PIL import Image, ImageOps, UnidentifiedImageError

from .. import storage
from ..config import settings

Image.MAX_IMAGE_PIXELS = 50_000_000  # protege contra "bombas de descompresión"
ALLOWED_FORMATS = {"JPEG", "PNG", "WEBP"}
MAIN_MAX = 1600
THUMB_MAX = 480
AVATAR_SIZE = 512


async def read_upload(file: UploadFile) -> bytes:
    data = await file.read(settings.max_upload_bytes + 1)
    if len(data) > settings.max_upload_bytes:
        raise HTTPException(413, f"La imagen supera {settings.max_upload_mb} MB")
    if not data:
        raise HTTPException(400, "Archivo vacío")
    return data


def _open_validated(data: bytes) -> Image.Image:
    """Comprueba el contenido real (no la extensión) y devuelve la imagen lista para editar."""
    try:
        probe = Image.open(io.BytesIO(data))
        probe.verify()  # detecta archivos corruptos o falsos
        img = Image.open(io.BytesIO(data))  # verify() deja el objeto inservible: se reabre
        if img.format not in ALLOWED_FORMATS:
            raise HTTPException(400, "Formato no permitido (usa JPG, PNG o WebP)")
        img.load()
    except HTTPException:
        raise
    except (UnidentifiedImageError, OSError, SyntaxError, Image.DecompressionBombError, ValueError):
        raise HTTPException(400, "El archivo no es una imagen válida")
    img = ImageOps.exif_transpose(img)  # aplica la rotación antes de quitar los metadatos
    return img.convert("RGBA" if "A" in img.getbands() else "RGB")


def _webp_bytes(img: Image.Image) -> bytes:
    buf = io.BytesIO()
    img.save(buf, format="WEBP", quality=82, method=4)  # sin exif= → no se copian metadatos
    return buf.getvalue()


def process_artwork_image(data: bytes) -> tuple[str, str]:
    """Devuelve (imagen_url, miniatura_url) ya guardadas en uploads/obras/."""
    img = _open_validated(data)
    main = img.copy()
    main.thumbnail((MAIN_MAX, MAIN_MAX))
    thumb = img.copy()
    thumb.thumbnail((THUMB_MAX, THUMB_MAX))
    name = storage.random_name()
    url = storage.save_bytes("obras", f"{name}.webp", _webp_bytes(main))
    try:
        thumb_url = storage.save_bytes("obras", f"{name}_thumb.webp", _webp_bytes(thumb))
    except Exception:
        storage.delete(url)  # evita dejar la imagen principal sin miniatura ni registro
        raise
    return url, thumb_url


def process_avatar(data: bytes) -> str:
    img = ImageOps.fit(_open_validated(data), (AVATAR_SIZE, AVATAR_SIZE))
    return storage.save_bytes("avatars", f"{storage.random_name()}.webp", _webp_bytes(img))
