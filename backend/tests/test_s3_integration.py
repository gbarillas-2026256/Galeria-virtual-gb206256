"""Almacenamiento contra un S3 REAL emulado (moto) con el cliente boto3 verdadero: firma, path-style,
endpoint propio, Content-Type, borrado y flujo completo de la API. Se omite si moto no está instalado."""
import json
import socket

import boto3
import pytest

pytest.importorskip("moto.server")
from moto.server import ThreadedMotoServer  # noqa: E402

import httpx  # noqa: E402

from app import storage  # noqa: E402
from app.config import settings  # noqa: E402
from conftest import img_bytes, register, upload  # noqa: E402

BUCKET = "galeria"


@pytest.fixture
def s3(monkeypatch):
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
    server = ThreadedMotoServer(ip_address="127.0.0.1", port=port, verbose=False)
    server.start()
    endpoint = f"http://127.0.0.1:{port}"
    httpx.post(f"{endpoint}/moto-api/reset")  # moto comparte estado dentro del proceso: partir de cero
    raw = boto3.client("s3", endpoint_url=endpoint, region_name="us-east-1", aws_access_key_id="k", aws_secret_access_key="s")
    raw.create_bucket(Bucket=BUCKET)
    raw.put_bucket_policy(Bucket=BUCKET, Policy=json.dumps({"Version": "2012-10-17", "Statement": [
        {"Effect": "Allow", "Principal": "*", "Action": "s3:GetObject", "Resource": f"arn:aws:s3:::{BUCKET}/*"}]}))
    for name, value in dict(s3_endpoint=endpoint, s3_region="us-east-1", s3_bucket=BUCKET, s3_access_key_id="k",
                            s3_secret_access_key="s", s3_public_base_url=f"{endpoint}/{BUCKET}").items():
        monkeypatch.setattr(settings, name, value)
    monkeypatch.setattr(storage, "IS_LOCAL", False)
    monkeypatch.setattr(storage, "_client", None)  # se crea el cliente real con la configuración del servicio
    keys = lambda: sorted(o["Key"] for o in raw.list_objects_v2(Bucket=BUCKET).get("Contents", []))
    yield raw, keys
    monkeypatch.setattr(storage, "_client", None)
    server.stop()


def test_roundtrip_public_url_content_type_and_delete(s3):
    raw, keys = s3
    url = storage.save_bytes("obras", "abc.webp", b"RIFFdatos")
    assert url == f"{settings.s3_public_base_url}/obras/abc.webp"
    r = httpx.get(url)
    assert r.status_code == 200 and r.headers["content-type"] == "image/webp" and r.content == b"RIFFdatos"
    assert raw.head_object(Bucket=BUCKET, Key="obras/abc.webp")["CacheControl"] == "public, max-age=31536000, immutable"
    storage.delete(url)
    assert keys() == []


def test_api_upload_replace_and_avatar_keep_bucket_clean(client, s3):
    _, keys = s3
    h = register(client)
    o = upload(client, h, titulo="Con S3").json()
    assert o["imagen_url"].startswith(settings.s3_public_base_url) and len(keys()) == 2
    assert httpx.get(o["miniatura_url"]).headers["content-type"] == "image/webp"

    before = set(keys())
    files = {"imagen": ("n.png", img_bytes(color=(0, 0, 255)), "image/png")}
    assert client.put(f"/api/artworks/{o['id']}", data={}, files=files, headers=h).status_code == 200
    assert len(keys()) == 2 and not before & set(keys())  # reemplazo: los archivos viejos se borran

    for color in ((1, 2, 3), (4, 5, 6)):
        client.post("/api/auth/me/avatar", headers=h, files={"imagen": ("a.png", img_bytes(color=color), "image/png")})
    assert len(keys()) == 3  # 2 de la obra + 1 avatar (el anterior se borró)
    assert upload(client, h, img=b"no soy imagen").status_code == 400 and len(keys()) == 3


def test_preflight_script_passes_against_real_bucket(s3, capsys):
    from scripts import check_production

    assert check_production.check_storage() is True
    out = capsys.readouterr().out
    assert "[OK  ] Escritura" in out and "URL pública devuelve el archivo" in out and "Borrado del archivo" in out
    assert "secret" not in out.lower().replace("s3_secret_access_key", "")  # no imprime claves
    _, keys = s3
    assert keys() == []  # el archivo de prueba no queda
