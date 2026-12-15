// Convierte las respuestas de la API al formato que ya usan los componentes (Fase 1)
import { API_URL } from '../api/client'

// Las rutas de imagen del backend son relativas (/uploads/...): se antepone el origen de la API
export const mediaUrl = (path) => {
  if (!path) return null
  return /^(https?:|data:|blob:)/.test(path) ? path : `${API_URL}${path}`
}

export function initialsAvatar(name = '?') {
  const initials = name.split(/\s+/).filter(Boolean).slice(0, 2).map((w) => w[0].toUpperCase()).join('') || '?'
  const svg = `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 200 200"><defs><linearGradient id="g" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#EF4036"/><stop offset="1" stop-color="#1a0b0a"/></linearGradient></defs><rect width="200" height="200" fill="url(#g)"/><text x="100" y="125" fill="#fff" font-family="monospace" font-size="72" text-anchor="middle">${initials}</text></svg>`
  return `data:image/svg+xml;utf8,${encodeURIComponent(svg)}`
}

const empty = { es: '', en: '' }

// artista: elemento de /artists o el campo `artista` de una obra (este trae menos datos)
export function adaptArtist(a) {
  return {
    id: a.slug,
    dbId: a.id,
    name: a.nombre,
    avatar: mediaUrl(a.avatar_url) || initialsAvatar(a.nombre),
    location: a.ubicacion ?? empty,
    bio: a.bio ?? empty,
    instagram: a.instagram ?? null,
    socials: [...(a.instagram ? [{ label: 'Instagram', url: a.instagram }] : []), ...(a.redes_sociales ?? [])],
  }
}

export function adaptArtwork(o) {
  return {
    id: o.slug, // los componentes (y el progreso local) usan el slug como id
    dbId: o.id, // id numérico para las peticiones a la API
    no: o.numero,
    title: o.titulo,
    technique: o.tecnica,
    origin: o.origen,
    credits: o.creditos,
    description: o.descripcion,
    year: o.ano,
    size: o.medidas,
    type: o.tipo,
    references: o.referencias ?? [],
    instagram: o.instagram_url || '',
    image: mediaUrl(o.imagen_url),
    thumb: mediaUrl(o.miniatura_url),
    artistId: o.artista.slug,
    featured: o.destacada,
    views: o.vistas,
    estado: o.estado,
    motivoRechazo: o.motivo_rechazo,
  }
}

export function adaptGallery({ artworks, artists }) {
  const works = artworks.map(adaptArtwork)
  const list = artists.map(adaptArtist)
  const byId = Object.fromEntries(list.map((a) => [a.id, a]))
  // Si una obra trae un artista que no está en /artists, se crea uno mínimo para no romper la interfaz
  for (const o of artworks) {
    if (!byId[o.artista.slug]) {
      const a = adaptArtist(o.artista)
      byId[a.id] = a
      list.push(a)
    }
  }
  return { artworks: works, artists: list, artistById: byId }
}
