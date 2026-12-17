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

## Backend (Fase 2.0)

La API FastAPI vive en [`backend/`](backend/README.md) (SQLite local, JWT, moderación de obras).
El frontend sigue usando datos simulados hasta la subfase 2.4.

## Documentación

Ver [`docs/ANALISIS.md`](docs/ANALISIS.md): arquitectura, modelo de datos, roadmap, backlog y guía del dominio `.com.gt`.
