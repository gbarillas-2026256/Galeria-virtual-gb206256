import { createContext, useCallback, useContext, useEffect, useState } from 'react'

const KEY = 'galeria_seen'
const Ctx = createContext(null)
export const useSeen = () => useContext(Ctx)

export function SeenProvider({ children }) {
  const [seen, setSeen] = useState(() => {
    try { return new Set(JSON.parse(localStorage.getItem(KEY) || '[]')) } catch { return new Set() }
  })

  useEffect(() => {
    try { localStorage.setItem(KEY, JSON.stringify([...seen])) } catch { /* modo privado */ }
  }, [seen])

  const markSeen = useCallback((id) => {
    setSeen((prev) => (prev.has(id) ? prev : new Set(prev).add(id)))
  }, [])
  // Une una lista (p. ej. el progreso del servidor) con el progreso local
  const addMany = useCallback((ids) => {
    setSeen((prev) => (ids.every((i) => prev.has(i)) ? prev : new Set([...prev, ...ids])))
  }, [])
  const resetSeen = useCallback(() => setSeen(new Set()), [])

  return <Ctx.Provider value={{ seen, markSeen, addMany, resetSeen }}>{children}</Ctx.Provider>
}
