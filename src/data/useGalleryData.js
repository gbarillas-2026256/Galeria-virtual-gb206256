import { artists, artworks, types } from './mockData'

const artistById = Object.fromEntries(artists.map((a) => [a.id, a]))

// Fase 2: aquí se cambia el mock por la API (ver docs/ANALISIS.md)
export function useGalleryData() {
  return { artworks, artists, types, artistById, loading: false }
}
