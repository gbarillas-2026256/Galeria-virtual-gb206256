"""Verificación previa al despliegue: comprueba la base de datos y el almacenamiento con TUS variables.

Uso, desde backend/ (con las mismas variables que tendrá Render, p. ej. exportadas en tu terminal):

    python -m scripts.check_production              # base de datos + almacenamiento
    python -m scripts.check_production --skip-storage

Qué hace (no toca datos de la app):
  - Base de datos: conecta, muestra versión/base/SSL, compara la revisión de Alembic con la del
    código y comprueba que existan las tablas.
  - Almacenamiento S3: sube un archivo de prueba en _preflight/, lo lee por la URL pública,
    lo borra y confirma que ya no está.
Nunca imprime contraseñas ni claves. Código de salida 0 = todo bien; 1 = algo falló.
"""
import argparse
import secrets
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

BACKEND = Path(__file__).resolve().parents[1]
FAILED = False


def report(status: str, message: str) -> None:
    global FAILED
    if status == "FAIL":
        FAILED = True
    print(f"[{status:<4}] {message}")


def client_uses_ssl(conn) -> bool | None:
    """TLS visto desde el cliente (psycopg3).

    No usar pg_stat_ssl: a través del pooler de Supabase (Supavisor) esa vista describe la
    conexión interna pooler→PostgreSQL (puede ir sin TLS), no la del cliente→pooler.
    """
    raw = getattr(conn, "connection", None)
    inner = getattr(raw, "driver_connection", None)
    if inner is None:
        inner = getattr(raw, "dbapi_connection", None)
    if inner is not None:
        raw = inner
    pgconn = getattr(raw, "pgconn", None)
    if pgconn is not None:
        ssl_in_use = getattr(pgconn, "ssl_in_use", None)
        if ssl_in_use is not None:
            return bool(ssl_in_use)
    ssl_in_use = getattr(getattr(raw, "info", None), "ssl_in_use", None)
    return ssl_in_use if isinstance(ssl_in_use, bool) else None


def check_db() -> bool:
    from alembic.config import Config
    from alembic.script import ScriptDirectory
    from sqlalchemy import inspect, text
    from sqlalchemy.engine import make_url

    from app.config import settings
    from app.db import IS_SQLITE, engine

    url = make_url(settings.sqlalchemy_url)
    where = f"{url.host or 'archivo local'}:{url.port or ''}/{url.database}".replace(":/", "/")
    if IS_SQLITE:
        report("WARN", f"La base es SQLite ({url.database}): sirve para desarrollo, no para producción.")
    ok = True
    try:
        t0 = time.perf_counter()
        with engine.connect() as conn:
            ms = (time.perf_counter() - t0) * 1000
            if not IS_SQLITE:
                version = conn.execute(text("select version()")).scalar().split(",")[0]
                report("OK", f"Conexión a PostgreSQL ({where}) en {ms:.0f} ms · {version}")
                ssl = client_uses_ssl(conn)
                if ssl is None:
                    report("WARN", "No se pudo comprobar SSL del cliente (driver sin información TLS)")
                else:
                    report("OK" if ssl else "WARN", "Conexión cifrada con SSL (cliente → servidor)" if ssl else
                           "La conexión NO usa SSL (agrega ?sslmode=require a DATABASE_URL en producción)")
            else:
                report("OK", f"Conexión a SQLite en {ms:.0f} ms")

            cfg = Config(str(BACKEND / "alembic.ini"))
            cfg.set_main_option("script_location", str(BACKEND / "alembic"))
            head = ScriptDirectory.from_config(cfg).get_current_head()
            tables = set(inspect(conn).get_table_names())
            current = conn.execute(text("select version_num from alembic_version")).scalar() if "alembic_version" in tables else None
            if current == head:
                report("OK", f"Migraciones al día (revisión {head})")
            else:
                report("WARN" if current is None else "FAIL",
                       f"Migraciones: la base está en {current or 'sin migrar'} y el código en {head}. "
                       "Se aplican solas con 'alembic upgrade head' (start.sh lo hace en cada arranque).")
                ok = ok and current is None
            missing = {"usuarios", "obras", "obras_vistas"} - tables
            if missing and current == head:
                report("FAIL", f"Faltan tablas: {', '.join(sorted(missing))}")
                ok = False
    except Exception as exc:
        report("FAIL", f"No se pudo conectar a la base: {type(exc).__name__}. Revisa DATABASE_URL "
                       "(usuario, host del Session pooler, ?sslmode=require y contraseña con caracteres "
                       "especiales codificados, p. ej. @ → %40).")
        ok = False
    return ok


def check_storage() -> bool:
    from app import storage
    from app.config import settings

    if storage.IS_LOCAL:
        report("WARN", "STORAGE_BACKEND=local: las imágenes se guardan en disco (efímero en Render gratis).")
        return True
    key = f"_preflight/{secrets.token_hex(6)}.txt"
    body = b"preflight-ok"
    client = storage._s3_client()
    ok = True
    try:
        client.put_object(Bucket=settings.s3_bucket, Key=key, Body=body, ContentType="text/plain")
        report("OK", f"Escritura en el bucket '{settings.s3_bucket}' ({settings.s3_endpoint.split('//')[-1].split('/')[0]})")
    except Exception as exc:
        report("FAIL", f"No se pudo escribir en el bucket: {type(exc).__name__}. Revisa S3_ENDPOINT, "
                       "S3_REGION, S3_BUCKET y las claves S3_ACCESS_KEY_ID / S3_SECRET_ACCESS_KEY.")
        return False
    public = storage._public_base() + key
    try:
        with urllib.request.urlopen(public, timeout=20) as r:
            if r.status == 200 and r.read() == body:
                report("OK", "La URL pública devuelve el archivo (el bucket es público y S3_PUBLIC_BASE_URL es correcta)")
            else:
                report("FAIL", f"La URL pública respondió {r.status} con otro contenido")
                ok = False
    except urllib.error.HTTPError as exc:
        report("FAIL", f"La URL pública respondió HTTP {exc.code}: ¿bucket marcado como Public? ¿S3_PUBLIC_BASE_URL correcta?")
        ok = False
    except Exception as exc:
        report("FAIL", f"No se pudo leer la URL pública: {type(exc).__name__}")
        ok = False
    try:
        client.delete_object(Bucket=settings.s3_bucket, Key=key)
        report("OK", "Borrado del archivo de prueba")
    except Exception as exc:
        report("FAIL", f"No se pudo borrar el archivo de prueba ({type(exc).__name__}); queda '{key}' en el bucket")
        ok = False
    return ok


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--skip-db", action="store_true")
    ap.add_argument("--skip-storage", action="store_true")
    args = ap.parse_args()
    try:
        from app.config import settings  # valida las variables al importar
    except Exception as exc:
        print(f"[FAIL] Configuración inválida: {exc}", file=sys.stderr)
        return 1
    print(f"Verificación previa · base: {settings.sqlalchemy_url.split(':')[0]} · almacenamiento: {settings.storage_backend}")
    if not args.skip_db:
        check_db()
    if not args.skip_storage:
        check_storage()
    print("\nResultado:", "HAY FALLOS" if FAILED else "todo en orden")
    return 1 if FAILED else 0


if __name__ == "__main__":
    raise SystemExit(main())
