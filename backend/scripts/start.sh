#!/usr/bin/env sh
# Arranque de producción (Render):
#   1. Aplica migraciones (crea las tablas en PostgreSQL en el primer deploy).
#   2. Si ADMIN_EMAIL y ADMIN_PASSWORD están definidos, crea/promueve al admin
#      (idempotente). Quita ADMIN_PASSWORD del panel tras el primer despliegue.
#      Para recuperar un admin con la clave olvidada (Render gratis no tiene terminal):
#      define ADMIN_PASSWORD (la nueva) y ADMIN_RESET_PASSWORD=1, despliega, y quita ambas.
#   3. Levanta uvicorn SIN confiar en X-Forwarded-For (--no-proxy-headers). La IP del
#      cliente para el rate limit sale de TRUSTED_CLIENT_IP_HEADER (CF-Connecting-IP en
#      Render, puesto por Cloudflare); ver backend/README.md.
set -eu

alembic upgrade head

if [ -n "${ADMIN_EMAIL:-}" ] && [ -n "${ADMIN_PASSWORD:-}" ]; then
    reset=""
    case "${ADMIN_RESET_PASSWORD:-}" in
        1|true|TRUE|yes|YES) reset="--reset-password" ;;
    esac
    # shellcheck disable=SC2086  # $reset vacío debe desaparecer, no pasar como argumento ""
    python -m scripts.create_admin --email "$ADMIN_EMAIL" --nombre "${ADMIN_NAME:-Admin}" $reset
fi

exec uvicorn app.main:app \
    --host 0.0.0.0 \
    --port "${PORT:-8000}" \
    --no-proxy-headers
