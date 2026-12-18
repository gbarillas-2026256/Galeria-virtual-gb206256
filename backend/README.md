# Galería Chaos — API (FastAPI)

Backend de la Fase 2.0: autenticación JWT, obras con moderación, progreso "captura" y panel de admin.
SQLite local + imágenes en `uploads/`. Documentación interactiva en `/docs`.

## Correr en tu PC

**Windows (PowerShell o CMD), desde la carpeta `backend/`:**
```bat
python -m venv venv
venv\Scripts\activate
pip install -r requirements-dev.txt
copy .env.example .env
python -c "import secrets; print(secrets.token_hex(32))"
```
Pega el valor generado en `SECRET_KEY=` dentro de `.env`, y luego:
```bat
alembic upgrade head
python -m scripts.create_admin --email tu@correo.com --nombre "Tu Nombre"
uvicorn app.main:app --reload --port 8000
```
**macOS / Linux:** igual, con `source venv/bin/activate` y `cp .env.example .env`.

Abre <http://localhost:8000/docs>. Pulsa **Authorize** e ingresa el token que devuelve `POST /api/auth/login`.

## Pruebas
```bash
pytest -q
```
Usan una base SQLite y una carpeta temporales; no tocan tus datos. Para correrlas contra un PostgreSQL real (p. ej. un proyecto de staging):
```bash
TEST_DATABASE_URL="postgresql://usuario:clave@host:puerto/bd" pytest -q
```
(Usa una base de pruebas: la suite borra y recrea las tablas.)

## Producción (Subfase 2.5)

### 1. PostgreSQL + imágenes en Supabase (recomendado)
Un solo proyecto de Supabase (crear uno **nuevo**, separado del de Solenne.gt) da base PostgreSQL y Storage:

1. **Base de datos:** *Project Settings → Database → Connection string*. Copia la URL del **Session pooler** (puerto 5432) o del **Transaction pooler** (puerto 6543). El código acepta `postgresql://...` y la normaliza a `postgresql+psycopg://` automáticamente; con el pooler en modo transacción desactiva los prepared statements para que no falle.
2. **Imágenes:** *Storage → New bucket* → nombre `galeria`, marcado **Public**.
3. **Credenciales S3:** *Storage → S3 Configuration* (o *Access keys*): genera un par `Access Key ID` / `Secret Access Key`. De ahí salen:
   - `S3_ENDPOINT=https://<project-ref>.supabase.co/storage/v1/s3`
   - `S3_REGION=<la región que muestra esa pantalla, p.ej. us-east-1>`
   - `S3_BUCKET=galeria`
   - `S3_ACCESS_KEY_ID=...` / `S3_SECRET_ACCESS_KEY=...`
   - `S3_PUBLIC_BASE_URL=https://<project-ref>.supabase.co/storage/v1/object/public/galeria`

El mismo código funciona con Cloudflare R2 o AWS S3 (son API S3-compatible); solo cambian endpoint/región/URL pública.

### 2. Backend en Render
El repo incluye `render.yaml` en la raíz (Blueprint). En Render: **New + → Blueprint → conecta el repo**; crea el servicio `galeria-chaos-api` con:
- Build: `pip install -r requirements.txt` — Start: `sh scripts/start.sh` (aplica `alembic upgrade head`, crea/promueve al admin si hay `ADMIN_EMAIL` + `ADMIN_PASSWORD`, y arranca `uvicorn` con `--proxy-headers` y `--forwarded-allow-ips="*"` para que el rate limit use la IP real del cliente).
- Health check: `/health`.
- Variables con `sync: false` que se rellenan en el panel: `DATABASE_URL`, `S3_ENDPOINT`, `S3_REGION`, `S3_BUCKET`, `S3_ACCESS_KEY_ID`, `S3_SECRET_ACCESS_KEY`, `S3_PUBLIC_BASE_URL`, `ADMIN_EMAIL`, `ADMIN_PASSWORD`. `SECRET_KEY` la genera Render (`generateValue: true`); no reutilices la de tu `.env` local.
- **Admin la primera vez:** define `ADMIN_EMAIL` y `ADMIN_PASSWORD` y despliega. El log mostrará `Admin listo: ...`. Después **borra `ADMIN_PASSWORD`** del panel (el script ya no lo necesita; volver a desplegar no cambia nada).
- `ALLOWED_ORIGINS` ya incluye `https://galeria-virtual-gb206256.efrainbarillas19.workers.dev` y `http://localhost:5173`; si añades dominio propio, agrégalo ahí (separado por comas).

> En Render gratuito el servicio se duerme tras ~15 min de inactividad (despierta en ~50 s) y el disco es efímero: por eso las imágenes van a Supabase Storage/R2 y la base a PostgreSQL. El frontend ya muestra el aviso de "puede tardar hasta un minuto".

### 3. Frontend en Cloudflare (después de que Render tenga URL pública)
En Cloudflare → el Worker del frontend → **Settings → Build → Build variables and secrets**: agrega `VITE_API_URL=https://<tu-servicio>.onrender.com` (solo el origen, sin `/api`) y redespliega (push o Retry build). Ahí recién sale de **MODO DEMO**.

### Variables nuevas del backend
| Variable | Uso |
|----------|-----|
| `STORAGE_BACKEND` | `local` (desarrollo) o `s3` (producción) |
| `S3_ENDPOINT` / `S3_REGION` / `S3_BUCKET` | Bucket S3-compatible |
| `S3_ACCESS_KEY_ID` / `S3_SECRET_ACCESS_KEY` | Credenciales del bucket (secretas) |
| `S3_PUBLIC_BASE_URL` | Prefijo de las URLs públicas de las imágenes |
| `ADMIN_NAME` | Nombre del admin al crearlo con `start.sh` (opcional) |

## Reglas importantes
- Registro abierto (rol `usuario`). Al subir su primera obra, el usuario pasa a `artista`. El rol `admin` solo se asigna con `scripts/create_admin.py` o desde `PATCH /api/admin/users/{id}`.
- Toda obra de un no-admin queda `pendiente`; las del admin se publican directo. El número Pokédex se asigna al aprobar (máx. + 1).
- Editar con `PUT /api/artworks/{id}` (multipart): solo se cambian los campos enviados. Un campo vacío (`""`) se ignora; para vaciar uno usa `limpiar=medidas,origen_es`.
- Cambiar la imagen de una obra aprobada, o editar una rechazada, la devuelve a `pendiente`.
- `DELETE` es borrado suave (`estado = borrada`); los archivos se conservan.
- `POST /api/me/seen/bulk` acepta slugs o ids (el frontend guarda slugs) y no suma a `vistas`.
- Las URLs de imágenes son relativas (`/uploads/obras/xxx.webp`): el frontend debe anteponer la URL base de la API.

## Migraciones
```bash
alembic revision --autogenerate -m "describe el cambio"
alembic upgrade head
```
