# Galería Chaos — API (FastAPI)

API de Galería Chaos: autenticación JWT, obras con moderación, progreso "captura", panel de admin y almacenamiento de imágenes local o S3-compatible (Supabase Storage en producción). Documentación interactiva en `/docs`.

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

El comando `create_admin` pide la contraseña por teclado. Para cambiar la contraseña de un admin existente usa `--reset-password` (también la pide por teclado, o toma `ADMIN_PASSWORD` si está definida en el entorno). No guardes contraseñas en `.env` ni en el repositorio.

Abre <http://localhost:8000/docs>. Pulsa **Authorize** e ingresa el token que devuelve `POST /api/auth/login`.

## Pruebas

```bash
pytest -q
```

Las `61` pruebas usan una base SQLite y una carpeta temporales; no tocan tus datos. Incluyen pruebas con un S3 emulado (`moto`, en `requirements-dev.txt`), del script `start.sh` y de las migraciones de Alembic. En Windows sin `sh` POSIX se omiten las 5 pruebas de `scripts/start.sh` (se ejecutan con Git Bash o WSL).

Para correrlas contra un PostgreSQL real:

```bash
TEST_DATABASE_URL="postgresql://usuario:clave@host:puerto/galeria_test" pytest -q
```

**La suite borra y recrea las tablas.** Por seguridad se niega a correr si el nombre de la base no contiene `test` (así no se puede lanzar por accidente contra la base de producción). Nunca la apuntes a la base de Supabase real: crea una base aparte (p. ej. un PostgreSQL local con Docker).

## Producción (Fase 2.5)

### Estado desplegado actual

| Componente | Configuración |
|---|---|
| API | Render Free, servicio `galeria-chaos-api`, región `virginia`, base <https://galeria-chaos-api.onrender.com> |
| Base de datos | Supabase Free PostgreSQL vía `DATABASE_URL` (Session pooler, SSL) |
| Imágenes | Supabase Storage, bucket público `galeria`, API S3-compatible |
| Arranque | `sh scripts/start.sh` (Alembic → bootstrap condicional del admin → `uvicorn --no-proxy-headers`) |
| Rate limit | IP del cliente desde `TRUSTED_CLIENT_IP_HEADER=CF-Connecting-IP` (Cloudflare delante de Render) |
| Health check | `GET /health` y `GET /api/health` (hace `SELECT 1`; devuelve 503 si la base no responde) |
| Frontend | Cloudflare Workers, <https://galeria-virtual-gb206256.efrainbarillas19.workers.dev/> |

### 1. PostgreSQL + imágenes en Supabase

Un solo proyecto de Supabase dedicado a Galería Chaos da base PostgreSQL y Storage:

1. **Base de datos:** *Project Settings → Database → Connection string*. Copia la URL del **Session pooler** (puerto 5432, la usada en este proyecto) con SSL (`?sslmode=require`). El código acepta `postgresql://...` y `postgres://...`, y los normaliza a `postgresql+psycopg://` automáticamente; los prepared statements están desactivados para que funcione también con el Transaction pooler (puerto 6543).
   - Si la contraseña tiene caracteres especiales (`@ : / ? # %`), **codifícalos** en la URL (`@` → `%40`). Es la causa más común de "no se pudo conectar".
   - En modo sesión cada conexión del pool ocupa una conexión real del pooler, y el máximo lo fija el *Pool Size* del proyecto. Por eso el pool de la app es pequeño (`DB_POOL_SIZE=5`, `DB_MAX_OVERFLOW=2`); no lo subas sin revisar ese valor en Supabase.
2. **Imágenes:** *Storage → New bucket* → nombre `galeria`, marcado **Public**.
3. **Credenciales S3:** *Storage → S3 Configuration* (o *Access keys*): genera un par `Access Key ID` / `Secret Access Key`. De ahí salen:
   - `S3_ENDPOINT=https://<project-ref>.storage.supabase.co/storage/v1/s3`
   - `S3_REGION=us-east-1` (o la región que muestre el proyecto)
   - `S3_BUCKET=galeria`
   - `S3_ACCESS_KEY_ID=...` / `S3_SECRET_ACCESS_KEY=...`
   - `S3_PUBLIC_BASE_URL=https://<project-ref>.supabase.co/storage/v1/object/public/galeria`

   Las URLs que se guardan en `imagen_url` son absolutas. El frontend acepta tanto estas URLs absolutas como las relativas `/uploads/...` del modo local (`mediaUrl`). Si un objeto se borra o no existe, Supabase puede responder **HTTP 400** en la URL pública en lugar de 404; es el comportamiento esperado.

### 2. Backend en Render

El repo incluye `render.yaml` en la raíz (Blueprint). En Render: **New + → Blueprint → conecta el repo**; crea el servicio `galeria-chaos-api` con:

- Root directory: `backend`.
- Build command: `pip install -r requirements.txt`.
- Start command: `sh scripts/start.sh` (aplica `alembic upgrade head`, crea o promueve al admin si existen `ADMIN_EMAIL` + `ADMIN_PASSWORD`, y arranca `uvicorn` con `--no-proxy-headers`).
- Plan: Free, región `virginia` (cercana a Supabase `us-east-1`).
- Health check path: `/health`.

`render.yaml` ya trae los valores **no secretos** del proyecto (endpoint, región, bucket y URL pública de Supabase, y `ALLOWED_ORIGINS` solo con el frontend publicado). En el panel solo se rellenan las variables `sync: false`: `DATABASE_URL`, `S3_ACCESS_KEY_ID`, `S3_SECRET_ACCESS_KEY`, `ADMIN_EMAIL` y `ADMIN_PASSWORD`. `SECRET_KEY` la genera Render (`generateValue: true`); no reutilices la de tu `.env` local.

**Variables de entorno del backend:**

| Variable | Uso |
|---|---|
| `PYTHON_VERSION` | `3.12.7` (definida en `render.yaml`) |
| `DATABASE_URL` | URL de PostgreSQL de Supabase (Session pooler, SSL); nunca se guarda en el repo |
| `SECRET_KEY` | Firma JWT; en Render se genera automáticamente (`generateValue: true`) |
| `ALLOWED_ORIGINS` | Orígenes permitidos separados por comas. En `render.yaml` (producción) solo el Worker; en local el valor por defecto incluye también `http://localhost:5173` |
| `TRUSTED_CLIENT_IP_HEADER` | Cabecera confiable con la IP del cliente para el rate limit; en Render: `CF-Connecting-IP`. Vacía en local (usa la IP de la conexión). **Nunca uses `X-Forwarded-For`** |
| `ACCESS_TOKEN_MINUTES` | Duración del token de acceso (60 por defecto) |
| `STORAGE_BACKEND` | `s3` en producción; `local` en desarrollo |
| `S3_ENDPOINT` / `S3_REGION` / `S3_BUCKET` | Conexión al bucket S3-compatible (Supabase Storage) |
| `S3_ACCESS_KEY_ID` / `S3_SECRET_ACCESS_KEY` | Credenciales S3 (secretas; solo en el panel de Render) |
| `S3_PUBLIC_BASE_URL` | Prefijo de las URLs públicas de las imágenes |
| `DB_POOL_SIZE` / `DB_MAX_OVERFLOW` | Pool de conexiones a PostgreSQL (por defecto 5 y 2) |
| `ADMIN_EMAIL` | Correo del admin para el bootstrap inicial y valor por defecto de `create_admin`; se conserva |
| `ADMIN_PASSWORD` | Solo para el primer bootstrap si también existe `ADMIN_EMAIL`; se retira del panel después de crear el admin |
| `ADMIN_NAME` | Nombre del admin al crearlo durante el bootstrap (opcional) |
| `ADMIN_RESET_PASSWORD` | `1` = al arrancar, fija `ADMIN_PASSWORD` como nueva clave del admin (úsalo una vez y bórralo) |
| `MAX_UPLOAD_MB` | Tamaño máximo de imagen en MB (5 por defecto) |
| `RATE_LIMIT_ENABLED` | Activa/desactiva el rate limit (activo por defecto) |

- **Admin la primera vez:** define `ADMIN_EMAIL` y `ADMIN_PASSWORD` y despliega. El log mostrará `Admin listo: ...`. Después **borra `ADMIN_PASSWORD`** del panel (el script ya no lo necesita; volver a desplegar no cambia la contraseña). `render.yaml` conserva `ADMIN_PASSWORD` con `sync: false` para permitir un bootstrap inicial en un despliegue nuevo; no debe quedar configurada en el servicio en operación normal.
- **Admin con la clave olvidada** (Render gratis no tiene terminal): define `ADMIN_PASSWORD` (la nueva) y `ADMIN_RESET_PASSWORD=1`, despliega, y borra ambas.
- **Cambio de contraseña:** desde `backend/`, ejecuta `python -m scripts.create_admin --email <correo-admin> --reset-password` con el entorno apuntando a la base de producción; el comando pide la contraseña por teclado (o usa `ADMIN_PASSWORD` si se define solo para esa ejecución). No pegues credenciales ni contraseñas en el repo, en la documentación ni en el chat.
- `ALLOWED_ORIGINS` en `render.yaml` contiene solo `https://galeria-virtual-gb206256.efrainbarillas19.workers.dev`; si añades un dominio propio al frontend, agrégalo ahí (separado por comas) y vuelve a desplegar.

> En Render gratuito el servicio se duerme tras ~15 min de inactividad (despierta en ~30–60 s) y el disco es efímero: por eso las imágenes van a Supabase Storage y la base a PostgreSQL. El frontend ya muestra el aviso de "puede tardar hasta un minuto" y usa timeouts de 90 s para galería/autenticación y 60 s para subidas.

### 3. Rate limit y cabecera del cliente

`start.sh` arranca Uvicorn con `--no-proxy-headers` para que **no** reemplace la IP del cliente con `X-Forwarded-For`. En Render, el proxy conserva un `X-Forwarded-For` enviado por el cliente y lo antepone, así que confiar en esa cabecera permitiría inventar una IP distinta en cada intento.

En su lugar, la app lee `TRUSTED_CLIENT_IP_HEADER=CF-Connecting-IP` (configurado en `render.yaml`). Cloudflare está delante de Render, escribe esa cabecera y rechaza con HTTP 403 un `CF-Connecting-IP` enviado por el cliente. La app valida que el valor sea una IP; si falta o es inválido, usa la IP de la conexión. En local la variable queda vacía y se usa la IP de la conexión.

Si cambias de hosting, usas un dominio/proxy distinto o Render deja de estar detrás de Cloudflare, revisa `TRUSTED_CLIENT_IP_HEADER` y vuelve a ejecutar la verificación posterior al despliegue.

### 4. Frontend en Cloudflare Workers

El frontend publicado es un Worker de Cloudflare con activos estáticos, conectado a la rama `main`. La configuración del Worker vive en el panel de Cloudflare; el repositorio no incluye `wrangler.jsonc`, `wrangler.toml` ni otro archivo de Wrangler.

En Cloudflare → el Worker del frontend → configuración de build:

- Root directory: raíz del repositorio.
- Build command: `npm run build`.
- Output directory: `dist/`.
- Build variable: `VITE_API_URL=https://galeria-chaos-api.onrender.com` (solo el origen, sin `/api`; no es una variable de runtime).

`VITE_API_URL` se incrusta al compilar: si la cambias, hay que reconstruir y volver a desplegar el Worker. Si se omite, el frontend muestra las obras de ejemplo con el letrero **MODO DEMO** y oculta los enlaces de cuenta; el despliegue actual sí tiene la API configurada. Detalles y la propuesta de `wrangler.jsonc` (no activa) en [`docs/CLOUDFLARE.md`](../docs/CLOUDFLARE.md).

### 5. Verificaciones

**Antes del primer despliegue** (desde `backend/`, con las variables de producción exportadas en tu terminal; nunca las pegues en un archivo del repo):

```bash
python -m scripts.check_production
```

Comprueba la conexión a PostgreSQL (versión, SSL, revisión de Alembic, tablas) y hace una escritura/lectura pública/borrado de un archivo de prueba en el bucket. No imprime contraseñas ni claves. Código de salida 1 si algo falla (`--skip-db` / `--skip-storage` para probar por partes).

**Después del primer despliegue**, comprueba el límite de peticiones:

```bash
python backend/scripts/check_ratelimit.py --url https://<tu-servicio>.onrender.com
```

Hace intentos de login con un correo inexistente (A sin cabeceras falsas, B con `X-Forwarded-For` y `True-Client-IP` rotativos) y comprueba que en ambos casos aparezca 429; luego envía un `CF-Connecting-IP` falsificado a `/health` y espera el 403 de Cloudflare. Si algo falla, revisa `TRUSTED_CLIENT_IP_HEADER` y `--no-proxy-headers`. Además, desde otra red (datos del celular) justo después de la fase A, inicia sesión: no debe dar 429 (si da, todos los usuarios comparten una misma IP y el límite los bloquea entre sí).

### Si el almacenamiento falla

Los accesos a S3 tienen tiempos máximos (5 s de conexión, 20 s de lectura, 3 intentos). Si el bucket no responde, subir una imagen devuelve **503** ("Almacenamiento de imágenes no disponible") y no queda ningún registro ni archivo a medias.

### Notas de operación

- Render y Cloudflare están conectados a `main`: un push o merge puede disparar un despliegue. No hacer commit, push, merge ni despliegue sin aprobación explícita.
- No hay ping/keepalive configurado. El servicio de Render se duerme tras ~15 min sin tráfico y el proyecto de Supabase Free puede pausarse tras ~7 días de inactividad.
- Las pruebas de humo en producción deben usar datos temporales y dejar la base de datos y el bucket limpios al terminar.

## Reglas importantes

- Registro abierto (rol `usuario`). Al subir su primera obra, el usuario pasa a `artista`. El rol `admin` solo se asigna con `scripts/create_admin.py` o desde `PATCH /api/admin/users/{id}`.
- Toda obra de un no-admin queda `pendiente`; las del admin se publican directo. El número Pokédex se asigna al aprobar (máx. + 1).
- Editar con `PUT /api/artworks/{id}` (multipart): solo se cambian los campos enviados. Un campo vacío (`""`) se ignora; para vaciar uno usa `limpiar=medidas,origen_es`.
- Cambiar la imagen de una obra aprobada, o editar una rechazada, la devuelve a `pendiente`.
- `DELETE` es borrado suave (`estado = borrada`); los archivos se conservan.
- `POST /api/me/seen/bulk` acepta slugs o ids (el frontend guarda slugs) y no suma a `vistas`.
- Con `STORAGE_BACKEND=local` las URLs de imágenes son relativas (`/uploads/obras/...`); con `STORAGE_BACKEND=s3` son absolutas del bucket. El frontend acepta ambas.

## Migraciones

```bash
alembic revision --autogenerate -m "describe el cambio"
alembic upgrade head
```
