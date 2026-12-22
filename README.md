# Galería Chaos

Galería de arte virtual geek/otaku con estilo Evangelion/NERV (**Frontend React + API FastAPI**).

- Frontend: React 18 + Vite 6 + Tailwind CSS 3 + React Router 6
- Backend: Python + FastAPI + SQLAlchemy + Alembic + autenticación JWT (`61` pruebas en `pytest`, también contra PostgreSQL y S3 emulado)
- Galería tipo Pokédex (tipos con color, buscador, barra de captura, filtros)
- Transición tipo Bakugan (Canvas 2D, simplificada en móvil, sin sonido)
- Español / English sin recargar (`data-i18n`, `data-lang`, `aria-pressed`)
- Producción: frontend en Cloudflare Workers, API en Render Free (Virginia), PostgreSQL y Storage en Supabase Free.

## Desarrollo

```bash
npm install
npm run dev      # http://localhost:5173
npm run build    # genera dist/
```

Para usar la API local sin MODO DEMO, copia `.env.example` a `.env.local` (no se sube a git) y deja `VITE_API_URL=http://localhost:8000` (solo el origen, sin `/api`). El backend se levanta por separado; consulta [`backend/README.md`](backend/README.md).

## Tipografías

Orbitron (títulos) y Share Tech Mono (datos), cargadas desde Google Fonts en `index.html`. La clase `.title-rex` se conserva y resuelve a Orbitron; no hay fuentes propias en `public/fonts/`.

Los archivos de Generador Rex no están disponibles, por lo que se retiró su `@font-face` de `src/index.css` y la referencia en `tailwind.config.js`. Si más adelante se incorpora una fuente propia, hay que poner el archivo en `public/fonts/`, volver a agregar su `@font-face` en `src/index.css` y anteponerla a `rex` en `tailwind.config.js`.

## Despliegue actual

| Componente | Plataforma | Ubicación |
|---|---|---|
| Frontend | Cloudflare Workers (activos estáticos) | <https://galeria-virtual-gb206256.efrainbarillas19.workers.dev/> |
| API | Render Free (`galeria-chaos-api`, región Virginia) | <https://galeria-chaos-api.onrender.com> |
| Base de datos | Supabase Free PostgreSQL | Conexión del backend vía `DATABASE_URL` (Session pooler, SSL) |
| Imágenes | Supabase Storage | Bucket público `galeria` vía API S3-compatible |

### Frontend (Cloudflare Workers)

- El Worker está conectado a la rama `main`. La configuración de compilación y despliegue vive en el panel de Cloudflare; el repositorio **no incluye** `wrangler.jsonc`, `wrangler.toml` ni otro archivo de configuración de Wrangler.
- Build command: `npm run build` (desde la raíz del repo).
- Output directory: `dist/`.
- Variable de build: `VITE_API_URL=https://galeria-chaos-api.onrender.com` (solo el origen, sin `/api`).
- La build se probó con Vite 6.4.6; usar Node 20 o superior.
- `VITE_API_URL` es una variable de compilación: si se cambia, hay que volver a compilar/desplegar el Worker. **Sin `VITE_API_URL`** el frontend entra en MODO DEMO (obras de ejemplo, sin cuentas); el despliegue publicado sí está conectado a la API.
- Detalles, propuesta de `wrangler.jsonc` (no activa) y rutas SPA: [`docs/CLOUDFLARE.md`](docs/CLOUDFLARE.md).

### Backend (Render Free)

- Servicio `galeria-chaos-api` definido en [`render.yaml`](render.yaml), root `backend`, plan Free y región `virginia` (cerca de Supabase `us-east-1`).
- Build: `pip install -r requirements.txt`.
- Start: `sh scripts/start.sh` — aplica `alembic upgrade head`, ejecuta el bootstrap del admin solo si existen `ADMIN_EMAIL` y `ADMIN_PASSWORD`, y arranca `uvicorn` con `--no-proxy-headers`.
- Rate limit: la IP del cliente se toma de `TRUSTED_CLIENT_IP_HEADER=CF-Connecting-IP` (cabecera que Cloudflare escribe y protege delante de Render); no se confía en `X-Forwarded-For`. Ver [`backend/README.md`](backend/README.md#3-rate-limit-y-cabecera-del-cliente).
- Health check: `/health` (alias `/api/health`). Debe responder `200` con `db: ok`; devuelve `503` si la base no responde.
- `ADMIN_PASSWORD` solo se usa en el primer despliegue para crear el admin; después se retira del panel de Render y no debe quedar configurada. `ADMIN_EMAIL` se conserva. `SECRET_KEY` la genera Render (`generateValue: true`).
- `render.yaml` configura `ALLOWED_ORIGINS` en producción solo con la URL del Worker; el valor por defecto local incluye también `http://localhost:5173`. Si se agrega un dominio propio al frontend, hay que añadirlo ahí y volver a desplegar el backend.
- No guardes contraseñas, credenciales de base de datos, claves S3 ni `SECRET_KEY` en el repositorio ni en la documentación. La lista completa de variables y las verificaciones previas/posteriores al despliegue están en [`backend/README.md`](backend/README.md).

### Operación y límites

- Render Free duerme el servicio tras ~15 minutos sin tráfico; el primer request puede tardar hasta ~1 minuto en despertarlo. El frontend usa tiempos de espera de 90 s para galería/autenticación y 60 s para subidas.
- **No hay ping/keepalive configurado ni automatización de activación.** Supabase Free también puede pausar el proyecto tras ~7 días de inactividad.
- Render y Cloudflare están conectados a `main`: un push o merge puede disparar un despliegue. No hacer commit, push, merge ni despliegue sin aprobación explícita.

## Flujo local completo

1. Backend (ver [`backend/README.md`](backend/README.md) para entorno, `.env`, migraciones y admin):
   ```bash
   cd backend
   uvicorn app.main:app --reload --port 8000
   ```
2. Frontend: crea `.env.local` en la raíz (no se sube a git) y ejecuta:
   ```bash
   cp .env.example .env.local      # Windows: copy .env.example .env.local
   npm run dev                     # http://localhost:5173
   ```
3. Flujo: registrarse → subir obra (queda *pendiente*) → entrar como admin → Panel Admin → aprobar → la obra aparece en la galería con su número Pokédex.

## Documentación

- [`backend/README.md`](backend/README.md): instalación local, pruebas, Supabase, Render, variables, rate limit y Cloudflare.
- [`docs/CLOUDFLARE.md`](docs/CLOUDFLARE.md): despliegue del frontend, rutas SPA y propuesta de `wrangler.jsonc`.
- [`docs/ANALISIS.md`](docs/ANALISIS.md): análisis y roadmap inicial (documento de diseño; el estado desplegado vigente es el de este README y el del backend).
