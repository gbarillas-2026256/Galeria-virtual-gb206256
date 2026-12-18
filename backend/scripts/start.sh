#!/usr/bin/env sh
# Arranque de producción (Render):
#   1. Aplica migraciones (crea las tablas en PostgreSQL en el primer deploy).
#   2. Si ADMIN_EMAIL y ADMIN_PASSWORD están definidos, crea/promueve al admin
#      (idempotente). Quita ADMIN_PASSWORD del panel tras el primer despliegue.
#   3. Levanta uvicorn confiando en los headers del proxy para que el rate limit
#      use la IP real del cliente (--proxy-headers / --forwarded-allow-ips).
set -eu

alembic upgrade head

if [ -n "${ADMIN_EMAIL:-}" ] && [ -n "${ADMIN_PASSWORD:-}" ]; then
    python -m scripts.create_admin --email "$ADMIN_EMAIL" --nombre "${ADMIN_NAME:-Admin}"
fi

exec uvicorn app.main:app \
    --host 0.0.0.0 \
    --port "${PORT:-8000}" \
    --proxy-headers \
    --forwarded-allow-ips="*"
