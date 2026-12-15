import { useCallback } from 'react'
import { apiPost } from '../api/client'
import { useAuth } from '../context/AuthContext'
import { useSeen } from '../context/SeenContext'

// Al abrir una obra: la marca como vista (local) y, con sesión, la registra en el servidor
export function useOpenArtwork() {
  const { markSeen } = useSeen()
  const { isAuthenticated } = useAuth()
  return useCallback(
    (artwork) => {
      markSeen(artwork.id)
      if (isAuthenticated && artwork.dbId) apiPost(`/artworks/${artwork.dbId}/view`).catch(() => {})
    },
    [markSeen, isAuthenticated],
  )
}
