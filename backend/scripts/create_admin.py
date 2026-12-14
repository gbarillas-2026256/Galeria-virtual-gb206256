"""Crea (o promueve) el usuario administrador. Uso, desde backend/:

    python -m scripts.create_admin --email tu@correo.com --nombre "Tu Nombre"

Pide la contraseña por teclado (o usa la variable ADMIN_PASSWORD en entornos sin terminal).
Si el correo ya existe, solo lo promueve a admin y lo activa (no cambia la contraseña
salvo que uses --reset-password).
"""
import argparse
import getpass
import os
import sys

from sqlalchemy import select

from app.config import settings
from app.db import SessionLocal
from app.models import Usuario
from app.security import hash_password
from app.utils import slugify, unique_slug


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--email", default=settings.admin_email, help="por defecto: variable ADMIN_EMAIL")
    ap.add_argument("--nombre", default="Admin")
    ap.add_argument("--reset-password", action="store_true")
    args = ap.parse_args()
    if not args.email:
        print("Falta --email (o ADMIN_EMAIL en .env)", file=sys.stderr)
        return 1
    email = args.email.strip().lower()

    with SessionLocal() as db:
        user = db.scalar(select(Usuario).where(Usuario.email == email))
        if user and not args.reset_password:
            user.rol, user.activo = "admin", True
            db.commit()
            print(f"Usuario existente promovido a admin: {email}")
            return 0

        password = os.environ.get("ADMIN_PASSWORD") or getpass.getpass("Contraseña (8-64 caracteres): ")
        if not 8 <= len(password) <= 64 or len(password.encode()) > 72:
            print("La contraseña debe tener entre 8 y 64 caracteres.", file=sys.stderr)
            return 1
        if user:
            user.password_hash, user.rol, user.activo = hash_password(password), "admin", True
        else:
            db.add(Usuario(
                email=email, nombre=args.nombre, rol="admin",
                slug=unique_slug(db, Usuario, slugify(args.nombre, "admin")),
                password_hash=hash_password(password),
            ))
        db.commit()
        print(f"Admin listo: {email}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
