import { createContext, useCallback, useContext, useEffect, useMemo, useState } from 'react'
import { API_ENABLED, apiGet } from '../api/client'
import { adaptGallery } from './adapters'
import * as mock from './mockData'

const CACHE_KEY = 'galeria_cache_v1'
const SLOW_API_MS = 90000 // un servidor gratuito dormido puede tardar ~1 minuto en despertar

const Ctx = createContext(null)

const readCache = () => {
  try { return JSON.parse(localStorage.getItem(CACHE_KEY)) } catch { return null }
}

const emptyGallery = { artworks: [], artists: [], artistById: {} }
const mockGallery = {
  artworks: mock.artworks,
  artists: mock.artists,
  artistById: Object.fromEntries(mock.artists.map((a) => [a.id, a])),
}

export function GalleryDataProvider({ children }) {
  const [raw, setRaw] = useState(() => (API_ENABLED ? readCache() : null)) // { artworks, artists, ts }
  // loading = primera carga sin datos guardados · ready = datos de la API · demo = datos de ejemplo
  const [status, setStatus] = useState(() => (!API_ENABLED ? 'demo' : readCache() ? 'ready' : 'loading'))
  const [stale, setStale] = useState(false) // se muestran datos guardados porque la API no respondió

  const load = useCallback(async () => {
    if (!API_ENABLED) return
    try {
      const [artworks, artists] = await Promise.all([
        apiGet('/artworks', { timeoutMs: SLOW_API_MS }),
        apiGet('/artists', { timeoutMs: SLOW_API_MS }),
      ])
      const next = { artworks, artists, ts: Date.now() }
      setRaw(next)
      setStatus('ready')
      setStale(false)
      try { localStorage.setItem(CACHE_KEY, JSON.stringify(next)) } catch { /* modo privado */ }
    } catch {
      setStale(true)
      setStatus((s) => (s === 'ready' ? 'ready' : 'demo')) // sin datos guardados → ejemplos
    }
  }, [])

  useEffect(() => { load() }, [load])

  const data = useMemo(() => {
    if (status === 'ready' && raw) return adaptGallery(raw)
    return status === 'demo' ? mockGallery : emptyGallery // mientras carga no se mezclan obras de ejemplo
  }, [status, raw])

  const value = useMemo(
    () => ({
      ...data,
      types: mock.types,
      loading: status === 'loading',
      demo: status === 'demo',
      stale: status === 'ready' && stale,
      refresh: load,
    }),
    [data, status, stale, load],
  )
  return <Ctx.Provider value={value}>{children}</Ctx.Provider>
}

export const useGalleryData = () => useContext(Ctx)
