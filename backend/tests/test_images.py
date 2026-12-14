import io
import os

from PIL import Image

from conftest import file_path, img_bytes, register, upload


def test_upload_is_recoded_to_webp_with_thumbnail(client):
    h = register(client)
    r = upload(client, h, img=img_bytes(size=(3000, 2000)))
    assert r.status_code == 201
    big = Image.open(file_path(r.json()["imagen_url"]))
    thumb = Image.open(file_path(r.json()["miniatura_url"]))
    assert big.format == "WEBP" and max(big.size) == 1600
    assert thumb.format == "WEBP" and max(thumb.size) == 480
    name = r.json()["imagen_url"].rsplit("/", 1)[1]
    assert len(name) > 16 and name.endswith(".webp") and "x.png" not in name  # nombre aleatorio


def test_uploaded_file_is_served(client):
    h = register(client)
    url = upload(client, h).json()["imagen_url"]
    r = client.get(url)
    assert r.status_code == 200 and r.headers["content-type"] == "image/webp"


def test_exif_removed_and_orientation_applied(client):
    ex = Image.Exif()
    ex[0x010F] = "SecretCam"
    ex[0x010E] = "descripcion secreta"
    ex[0x0112] = 6  # girar 90° al mostrar
    jpg = img_bytes("JPEG", size=(200, 100), exif=ex)
    assert Image.open(io.BytesIO(jpg)).getexif().get(0x010F) == "SecretCam"  # el original sí trae metadatos
    h = register(client)
    r = upload(client, h, img=jpg, filename="foto.jpg")
    out = Image.open(file_path(r.json()["imagen_url"]))
    assert dict(out.getexif()) == {}
    assert out.size == (100, 200)  # la rotación quedó aplicada a los píxeles


def test_invalid_uploads_rejected(client):
    h = register(client)
    assert upload(client, h, img=b"esto no es una imagen", filename="falsa.png").status_code == 400
    assert upload(client, h, img=img_bytes("GIF"), filename="a.gif").status_code == 400  # formato no permitido
    assert upload(client, h, img=b"").status_code == 400
    r = upload(client, h, img=b"0" * (6 * 1024 * 1024))
    assert r.status_code == 413
    assert client.get("/api/me/artworks", headers=h).json() == []  # nada quedó guardado
    assert list((file_path("/uploads/obras/x").parent).iterdir()) == []


def test_oversized_request_rejected_early(client):
    h = register(client)
    r = client.post("/api/artworks", headers={**h, "content-length": str(20 * 1024 * 1024)},
                    data={"titulo_es": "x", "tecnica_es": "x", "tipo": "fuego"})
    assert r.status_code == 413


def test_avatar_upload_and_replace(client):
    h = register(client)
    r = client.post("/api/auth/me/avatar", headers=h, files={"imagen": ("a.png", img_bytes(size=(900, 400)), "image/png")})
    assert r.status_code == 200
    first = r.json()["avatar_url"]
    assert Image.open(file_path(first)).size == (512, 512)
    r2 = client.post("/api/auth/me/avatar", headers=h, files={"imagen": ("b.png", img_bytes(), "image/png")})
    assert r2.json()["avatar_url"] != first and not file_path(first).exists()  # el anterior se borra
    assert client.post("/api/auth/me/avatar", files={"imagen": ("a.png", img_bytes(), "image/png")}).status_code == 401
    assert client.post("/api/auth/me/avatar", headers=h, files={"imagen": ("a.png", b"basura", "image/png")}).status_code == 400
