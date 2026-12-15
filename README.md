# Galería Chaos

Galería de arte virtual geek/otaku con estilo Evangelion/NERV (**Frontend React + API FastAPI**).

- React 18 + Vite 6 + Tailwind CSS 3 + React Router 6
- Backend en Python + FastAPI + SQLAlchemy + Alembic + autenticación JWT (`35` pruebas en `pytest`)
- Galería tipo Pokédex (tipos con color, buscador, barra de captura, filtros)
- Transición tipo Bakugan (Canvas 2D, simplificada en móvil, sin sonido)
- Español / English sin recargar (`data-i18n`, `data-lang`, `aria-pressed`)

## Desarrollo

```bash
npm install
npm run dev      # http://localhost:5173
npm run build    # genera dist/
```

## Tipografía Generador Rex

Copia tu archivo de fuente a `public/fonts/` con uno de estos nombres:
`GeneradorRex.woff2`, `GeneradorRex.ttf` o `GeneradorRex.otf`.
La fuente solo trae letras A-Z, así que el CSS la limita con `unicode-range`
y el resto (tildes, números, signos) cae a Orbitron.

## Despliegue (Cloudflare Pages)

- Build command: `npm run build`
- Output directory: `dist`
- Variable de entorno: `NODE_VERSION=20`

## Backend y conexión (Fases 2.0 y 2.4)

La API FastAPI vive en [`backend/`](backend/README.md). El frontend se conecta a ella con la variable `VITE_API_URL`.

**Probar todo en tu PC (dos terminales):**

1. Backend (ver `backend/README.md` para crear el entorno, `.env`, migraciones y el admin):
   ```bash
   cd backend
   uvicorn app.main:app --reload --port 8000
   ```
2. Frontend: crea `.env.local` en la raíz (no se sube a git) con el **origen** del backend, sin `/api`:
   ```bash
   cp .env.example .env.local      # Windows: copy .env.example .env.local
   npm run dev                     # http://localhost:5173
   ```
3. Flujo: registrarse → subir obra (queda *pendiente*) → entrar como admin → Panel Admin → aprobar → la obra aparece en la galería con su número Pokédex.

**Sin `VITE_API_URL`** (como en el sitio publicado hoy) el frontend no hace peticiones: muestra las obras de ejemplo con el letrero *MODO DEMO* y oculta los enlaces de cuenta. Las variables `VITE_*` se incorporan al compilar: si las cambias en Cloudflare hay que volver a desplegar.

## Documentación

Ver [`docs/ANALISIS.md`](docs/ANALISIS.md): arquitectura, modelo de datos, roadmap, backlog y guía del dominio `.com.gt`.
