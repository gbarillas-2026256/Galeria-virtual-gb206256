# Cloudflare: despliegue del frontend

El sitio se sirve desde `*.workers.dev` (Cloudflare Workers con *static assets*), construido desde este repositorio.

## ¿Conviene agregar `wrangler.jsonc`?

**Qué aporta:** declarar en el repo que `dist/` se publica como sitio estático y que las rutas del SPA
(`/galeria`, `/artista/x`, `/admin`…) devuelven `index.html` al recargar o abrir un enlace directo
(`not_found_handling: "single-page-application"`). Sin esa opción, un Worker de assets responde 404 en
rutas que no son archivos reales.

**Estado comprobado (diciembre 2026):** las rutas `/galeria` y `/admin` responden HTTP 200
directamente (el fallback SPA ya funciona en el Worker actual). Si en el futuro alguna ruta directa
devuelve 404, conviene adoptar `wrangler.jsonc`. Para volver a comprobarlo, abre
`https://galeria-virtual-gb206256.efrainbarillas19.workers.dev/galeria` en una pestaña nueva o pulsa F5
estando en `/galeria`.

**Riesgo:** el `name` del archivo debe coincidir exactamente con el nombre del Worker en el panel
(*Workers & Pages*). Si no coincide, el build puede fallar o desplegar un Worker nuevo con otra URL.

## Cómo adoptarlo (cuando decidas)

1. Copia `docs/wrangler.propuesto.jsonc` a la raíz con el nombre `wrangler.jsonc`.
2. Verifica que `name` sea el nombre real del Worker.
3. Valida en local, sin credenciales y sin desplegar: `npm run build && npx wrangler deploy --dry-run`
   (en esta revisión la salida fue: lee `dist/`, "No bindings found", y termina sin errores).
4. Haz commit y push; revisa el log del build en Cloudflare.

La verificación en local no prueba el comportamiento en producción (el fallback SPA); el Worker actual ya se comprobó (ver arriba). Si adoptas `wrangler.jsonc`, vuelve a comprobar `/galeria` directamente tras desplegar.

## Variables de build

`VITE_API_URL` (origen del backend, sin `/api`) se define en el panel del Worker → *Settings → Build → Build variables and secrets*.
Es una variable de **compilación**: tras cambiarla hay que volver a desplegar. Ver `backend/README.md`.
