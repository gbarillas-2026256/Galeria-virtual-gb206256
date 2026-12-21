# Análisis completo — Galería de Arte Virtual (Evangelion · Pokédex · Bakugan)

> **Nota de estado (diciembre 2026):** este documento conserva el análisis y el roadmap iniciales. El estado desplegado vigente está en [`README.md`](../README.md) y [`backend/README.md`](../backend/README.md): frontend en Cloudflare Workers, API en Render Free (Virginia), PostgreSQL y Storage en Supabase. Las referencias a Cloudflare Pages, R2 y SQLite en este texto corresponden a decisiones iniciales ya reemplazadas.

## 1. Sitios de referencia

### Levitic Pro Audio (`levitic-pro-audio-gt-a.pages.dev`)
Landing de una sola página (anclas `#servicios`, `#galeria`, `#tienda`, `#cotiza`).

| Elemento | Cómo lo hace | Qué aplicar | Qué evitar |
|---|---|---|---|
| Navegación | Menú corto de 4 anclas + botón de WhatsApp fijo | Menú corto y un CTA único y visible | Una sola página: nuestra galería necesita rutas propias (perfiles, obras) |
| Galería | Filtros por chips (Todos, Noche, Atardecer, Vista aérea, Multitud) + leyenda corta por foto | Chips/filtros visibles encima del grid; leyenda breve | Filtros sin buscador: con más obras hace falta búsqueda |
| Conversión | Formulario de cotización que arma un mensaje y lo envía por WhatsApp; Instagram y Facebook en el pie | Contacto por WhatsApp + redes (ya incluido en `/contacto`) | Pedir demasiados campos |
| Tono | Textos cortos, titulares con énfasis | Microcopy breve en estilo HUD | — |

### Turicentro Rancho Entre Ríos (`turicentroranchoentrerios.com.gt`)
Sitio multipágina con rutas por idioma (`/es/...`, `/en/...`), toggle ES/EN en el encabezado y `canonical` por idioma.

| Elemento | Cómo lo hace | Qué aplicar | Qué evitar |
|---|---|---|---|
| Navegación | Experiencias, Galería, Precios, Ubicación, Contacto + botón "Reservas" | Menú plano de 5 enlaces + CTA | Menús profundos |
| Idiomas | URL por idioma y selector ES/EN | En Fase 5 considerar `/es` y `/en` en la URL para SEO; en Fase 1 se usa el patrón `data-i18n` del CV (sin recargar) | Duplicar páginas a mano |
| Galería | Miniaturas con enlace profundo (`/galeria?foto=piscinas`) | Enlace profundo a cada obra (`/galeria?obra=unidad-neon`) para compartir | — |
| Dominio | `.com.gt`, imágenes `.webp` de 960 px, `og-image` 1200×630 | Imágenes WebP, `og:image` y `meta description` por página | Imágenes sin optimizar |

## 2. Stack (confirmado)

| Capa | Elección | Nota |
|---|---|---|
| Frontend | React + Vite + Tailwind 3 + React Router 6 | Desplegado en Cloudflare Workers (activos estáticos) |
| i18n | Diccionario `translations.js` + `data-i18n` + `data-lang` | Mismo patrón del CV interactivo |
| Animación | CSS + Canvas 2D | Sin WebGL/Three.js |
| Backend | FastAPI (Python) + JWT | Fase 2 |
| BD | SQLite (local) → PostgreSQL/Supabase (producción) | SQLite en hosting gratuito con disco efímero se pierde al reiniciar |
| Imágenes | Fase 1: carpeta `public/art/`; producción: Supabase Storage (bucket público `galeria`) vía API S3-compatible | Guardar la URL en la BD, no el binario |

## 3. Arquitectura

### Mapa del sitio y rutas

| Ruta | Acceso | Descripción |
|---|---|---|
| `/` | Pública | Inicio (radar, estadísticas, destacadas) |
| `/galeria` | Pública | Pokédex + filtros + modal de obra |
| `/artista/:id` | Pública | Perfil de artista y sus obras |
| `/contacto` | Pública | Formulario + WhatsApp + redes |
| `/perfil` | Protegida (usuario) | Progreso de captura, mis datos |
| `/login`, `/registro` | Pública | Autenticación (Fase 2) |
| `/subir` | Protegida (artista) | Formulario de subida de obra (Fase 3) |
| `/mis-obras` | Protegida (artista) | Editar/borrar obras propias |
| `/admin` | Protegida (admin) | Aprobar, destacar, borrar, gestionar usuarios (Fase 4) |

### Roles

| Rol | Puede |
|---|---|
| Visitante | Ver galería y perfiles; progreso de captura guardado en el navegador |
| Usuario | Todo lo anterior + progreso guardado en su cuenta, comentarios |
| Artista | Usuario + subir/editar/borrar sus obras (quedan "pendientes" hasta que el admin las apruebe) |
| Admin (tú) | Aprobar, destacar, borrar obras; gestionar usuarios; sus obras se publican directo |

### Modelo de datos

```sql
users(id, email UNIQUE, password_hash, display_name, role CHECK(role IN ('user','artist','admin')),
      avatar_url, bio_es, bio_en, location_es, location_en, instagram, created_at)
user_links(id, user_id → users, label, url)

artwork_types(key PK, color)                  -- fuego, agua, electrico, planta, acero, espectro
artworks(id, no UNIQUE, artist_id → users, type_key → artwork_types,
         title_es, title_en, technique_es, technique_en, year, size,
         origin_es, origin_en, credits_es, credits_en,
         description_es, description_en, instagram_post_url, image_url,
         status CHECK(status IN ('pending','approved','rejected')),
         featured BOOL DEFAULT 0, created_at)
artwork_references(id, artwork_id → artworks, text)
seen(user_id → users, artwork_id → artworks, seen_at, PRIMARY KEY(user_id, artwork_id))
comments(id, artwork_id, user_id, body, status, created_at)       -- opcional, Fase 4+
```

Los textos bilingües se guardan en columnas `_es` / `_en` y la API los devuelve como `{ "es": "...", "en": "..." }`, igual que el mock actual.

### Flujo de subida de obra
1. El artista entra a `/subir` (JWT).
2. Formulario: imagen (JPG/PNG/WebP, máx. 5 MB) + título, tipo, técnica, año, medidas, origen, referencias (lista), créditos, descripción, publicación de Instagram, en ES y EN.
3. El backend valida, redimensiona (máx. 1600 px, genera miniatura), sube a Supabase Storage y crea la obra con `status = pending` (el admin publica directo).
4. El admin la aprueba en `/admin` (puede destacarla) y aparece en la galería con el siguiente número de Pokédex.

### i18n
- Interfaz: `translations.js` (`es` / `en`), claves `seccion.clave`, atributo `data-i18n` en cada texto.
- Cambio de idioma: actualiza `html[lang]`, `body[data-lang]` y `aria-pressed` de los botones `data-lang-btn`, sin recargar.
- Contenido de obras/artistas: pares `_es` / `_en` en la BD; si falta el inglés, se muestra el español.
- Descargas por idioma (CV/catálogo): archivos `*-ES.pdf` y `*-EN.pdf`, como en el CV interactivo.

## 4. Diseño

- **Paleta:** rojo NERV `#EF4036`, carbón `#0B0B0D`, panel `#141417`, plata `#B8BCC4`, blanco; acentos púrpura `#7B3FE4` (Eva-01) y verde `#9EF01A`.
- **Tipografías:** Orbitron (títulos y respaldo), Share Tech Mono (datos). Generador Rex no está disponible actualmente y se retiró su `@font-face`; si se incorpora en el futuro, solo tiene letras A–Z y se limita con `unicode-range`.
- **HUD/MAGI:** esquinas con corchetes (`.hud`), scanlines globales, radar giratorio, barras de carga/captura, parpadeo de estado.
- **Transición Bakugan (Canvas 2D):** ~1.2 s en escritorio: 1) la carta aparece y gira (0–20 %); 2) se abre en dos mitades dejando ver el portal (20–50 %); 3) el portal crece hasta cubrir la pantalla y ahí cambia la ruta (50–78 %); 4) un agujero circular revela la página nueva (80–100 %). En móvil (≤768 px o puntero táctil): 450 ms, solo portal + revelado, sin carta ni anillos, DPR 1. Con `prefers-reduced-motion` no hay animación. Sin sonido.
- **Wireframes (conceptuales):**
  - *Home:* título + subtítulo + 2 CTA a la izquierda, radar a la derecha; 3 contadores; barra de sincronización; 3 obras destacadas.
  - *Galería:* título, barra de captura, buscador, 4 filtros, grid 2/3/4 columnas; obras no vistas en gris.
  - *Modal:* izquierda centrada (avatar, nombre, ubicación, botón de perfil) | derecha (título, tipo, imagen, origen, técnica, año, medidas, créditos, referencias, descripción, Instagram, redes).
  - *Perfil de artista:* selector de artistas, cabecera con avatar y biografía, grid de obras.
  - *Subida:* formulario en 3 pasos (imagen → datos → revisión) con vista previa de la tarjeta Pokédex.
  - *Login/Registro:* panel `.hud` centrado, estilo consola.
  - *Selector ES/EN:* toggle de dos botones en el encabezado.

## 5. Roadmap

| Fase | Contenido | Resultado |
|---|---|---|
| 1 (hecha) | Frontend + mock + Evangelion + Pokédex + Bakugan + ES/EN | Sitio publicado en Cloudflare Workers |
| 2 | FastAPI + SQLite + registro/login (JWT) + `useGalleryData` contra la API | Usuarios reales |
| 3 | Subida de obras con metadatos + almacenamiento de imágenes | Galería con tus ~20 obras |
| 4 | Panel admin (aprobar/destacar/borrar), filtros server-side, comentarios | Multiusuario moderado |
| 5 (base hecha en 2.5) | Migrar a PostgreSQL/Supabase, SEO (rutas `/es` `/en`, sitemap, og:image), analítica, dominio `.com.gt` | PostgreSQL y Storage en Supabase + despliegue Render/Cloudflare completados; SEO y dominio propio pendientes |

## 6. Backlog técnico

| # | Tarea | Prioridad | Esfuerzo |
|---|---|---|---|
| 1 | Poner archivo Generador Rex en `public/fonts/` y revisar títulos | Alta | 0.5 h |
| 2 | Reemplazar mock por tus obras reales (WebP, ≤ 1600 px) | Alta | 3–4 h |
| 3 (hecha) | Desplegar en Cloudflare Workers | Alta | 1 h |
| 4 | Enlace profundo a obra (`?obra=id`) | Media | 2 h |
| 5 | FastAPI: modelos, `/artworks`, `/artists` | Alta | 1 día |
| 6 | Registro/login JWT + hash de contraseñas (argon2/bcrypt) | Alta | 1 día |
| 7 | Formulario de subida + validación de imágenes | Alta | 1.5 días |
| 8 | Almacenamiento S3-compatible (Supabase Storage) + miniaturas | Media | 0.5 día |
| 9 | Panel admin | Media | 1.5 días |
| 10 | Rate limiting, CORS estricto, límites de tamaño | Alta | 0.5 día |
| 11 | Tabla `seen` por usuario | Baja | 0.5 día |
| 12 | Comentarios + moderación | Baja | 1 día |
| 13 | SEO: `/es` `/en`, sitemap, og:image | Media | 1 día |
| 14 | Migración SQLite → PostgreSQL | Media | 0.5 día |
| 15 | Pruebas (Vitest + Playwright) | Baja | 1 día |

## 7. Dominio .com.gt — paso a paso

Datos verificados el 13/12/2026 en páginas de registradores; los **precios cambian y varían mucho**, confírmalos antes de pagar.

1. **Qué es:** `.gt` lo administra la Universidad del Valle de Guatemala (UVG) (`www.gt`, según IANA). `.com.gt` es un dominio de segundo nivel abierto a cualquier persona o empresa, por orden de llegada.
2. **Elige el nombre:** 3–63 caracteres, letras a–z, números y guion (no al inicio ni al final), sin tildes ni ñ (ejemplo: `galeria-otaku.com.gt`).
3. **Compara registradores** (todos revendedores; no encontré un listado oficial de registradores guatemaltecos accesible):
   - OVHcloud: `.com.gt` ≈ $40.99 el primer año y $45.99 de renovación (USD).
   - Netim: ≈ $50 + IVA al año.
   - Register.Domains: ≈ USD 73.98.
   - EuroDNS: ≈ €115 al año + €28 de instalación.
   - Algunos piden **mínimo 2 años** y Gandi indica un procedimiento especial con documentos para titulares ubicados en Guatemala. Revisa eso antes de comprar, o consulta directamente en `www.gt`.
4. **Compra:** busca el nombre, regístralo a tu nombre (nombre legal, correo y teléfono reales: sirven para recuperarlo), activa renovación automática y guarda el acceso al panel del registrador.
5. **Conéctalo al Worker de Cloudflare del frontend:**
   1. En Cloudflare: *Workers & Pages → tu Worker → Settings → Domains & Routes → Add custom domain* e ingresa `tudominio.com.gt`.
   2. Cloudflare te pedirá agregar el dominio a tu cuenta (plan gratis) y te dará **dos nameservers**.
   3. En el panel del registrador, cambia los *nameservers* por los de Cloudflare. Puede tardar de minutos a 24–48 h.
   4. Cloudflare configura el enrutamiento del dominio hacia el Worker y emite el certificado HTTPS automáticamente.
   5. Opcional: redirige `www` al dominio raíz.
6. **Backend:** si usas un subdominio (`api.tudominio.com.gt`), apúntalo al servicio de Render y agrega el dominio del frontend a `ALLOWED_ORIGINS` (CORS) en el backend.
7. **Correo:** reenvío gratuito con Cloudflare Email Routing o el correo incluido por el registrador.

## 8. Fase 2: pasar del mock a la API

1. `.env.local` → `VITE_API_URL=http://localhost:8000` (y la misma variable como variable de build en el Worker de Cloudflare).
2. Cambiar solo `src/data/useGalleryData.js` para pedir `/artworks` y `/artists` (convertirlo en *provider* para pedir una sola vez); los componentes no cambian.
3. FastAPI debe devolver el mismo formato que `mockData.js` (campos bilingües `{es,en}`, `no`, `image`, `artistId`).
4. CORS: `ALLOWED_ORIGINS` con `https://galeria-virtual-gb206256.efrainbarillas19.workers.dev` y `http://localhost:5173`.
5. Endpoints mínimos: `GET /artworks`, `GET /artists`, `POST /auth/register`, `POST /auth/login`, `POST /artworks`, `PATCH /admin/artworks/{id}`.

## 9. Preguntas abiertas

1. ¿Nombre definitivo y dominio deseado (sin tildes)?
2. ¿Número de WhatsApp, correo, Instagram y Facebook reales para `site` en `mockData.js`?
3. ¿Las obras de fanart (Evangelion u otras) se mostrarán con crédito de la propiedad original? ¿Aceptarán fanart los demás artistas?
4. ¿Los artistas nuevos publican directo o siempre con aprobación previa?
5. ¿Habrá comentarios o "me gusta" entre usuarios?
6. ¿Dónde alojarás el backend (Render, Fly.io, VPS) y quién paga si supera el plan gratis?
7. ¿Permitirás subir imágenes de gran tamaño o limitamos a 5 MB / 1600 px?
8. ¿Hay política de privacidad y términos de uso (obligatorio si recoges correos de usuarios)?
