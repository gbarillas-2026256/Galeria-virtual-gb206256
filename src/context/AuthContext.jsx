import { createContext, useCallback, useContext, useEffect, useMemo, useRef, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { API_ENABLED, apiGet, apiPost, clearToken, getToken, setToken } from '../api/client'
import { useSeen } from './SeenContext'

const USER_KEY = 'galeria_user'
const Ctx = createContext(null)
export const useAuth = () => useContext(Ctx)

const readUser = () => {
  try { return JSON.parse(localStorage.getItem(USER_KEY)) } catch { return null }
}
const writeUser = (u) => {
  try { u ? localStorage.setItem(USER_KEY, JSON.stringify(u)) : localStorage.removeItem(USER_KEY) } catch { /* modo privado */ }
}

export function AuthProvider({ children }) {
  const navigate = useNavigate()
  const { seen, addMany } = useSeen()
  const seenRef = useRef(seen)
  seenRef.current = seen

  const [token, setTokenState] = useState(() => (API_ENABLED ? getToken() : null))
  const [user, setUser] = useState(() => (API_ENABLED && getToken() ? readUser() : null)) // usuario guardado: se muestra al instante y se verifica
  const [loading, setLoading] = useState(() => API_ENABLED && !!getToken() && !readUser())

  const applyUser = useCallback((u) => {
    setUser(u)
    writeUser(u)
  }, [])

  // Une el progreso de "captura" local con el del servidor (en ambos sentidos)
  const syncSeen = useCallback(async () => {
    try {
      const local = [...seenRef.current].slice(0, 500)
      if (local.length) await apiPost('/me/seen/bulk', { ids: local })
      const remote = await apiGet('/me/seen')
      addMany(remote.slugs)
    } catch { /* se reintenta en el próximo inicio de sesión */ }
  }, [addMany])

  const refreshProfile = useCallback(async () => {
    const me = await apiGet('/auth/me')
    applyUser(me)
    return me
  }, [applyUser])

  // Restaurar sesión al recargar la página
  useEffect(() => {
    if (!API_ENABLED || !getToken()) { setLoading(false); return undefined }
    let alive = true
    apiGet('/auth/me', { silent401: true, timeoutMs: 90000 })
      .then((me) => {
        if (!alive) return
        applyUser(me)
        syncSeen()
      })
      .catch((e) => {
        if (!alive) return
        if (e.status === 401) { setTokenState(null); applyUser(null) } // token vencido: sesión cerrada
        // sin conexión: se conserva la sesión guardada
      })
      .finally(() => alive && setLoading(false))
    return () => { alive = false }
  }, [applyUser, syncSeen])

  // Una petición recibió 401 con sesión activa
  useEffect(() => {
    const onExpired = () => {
      setTokenState(null)
      applyUser(null)
      navigate('/login', { replace: true, state: { expired: true } })
    }
    window.addEventListener('auth:expired', onExpired)
    return () => window.removeEventListener('auth:expired', onExpired)
  }, [applyUser, navigate])

  const finishAuth = useCallback(async (res) => {
    setToken(res.access_token)
    setTokenState(res.access_token)
    let me = res.user
    try { me = await apiGet('/auth/me') } catch { /* se usa el usuario de la respuesta */ }
    applyUser(me)
    syncSeen() // no bloquea el inicio de sesión
    return me
  }, [applyUser, syncSeen])

  const login = useCallback(
    async (email, password) => finishAuth(await apiPost('/auth/login', { email, password })),
    [finishAuth],
  )
  const register = useCallback(
    async ({ nombre, email, password }) => finishAuth(await apiPost('/auth/register', { nombre, email, password })),
    [finishAuth],
  )
  const logout = useCallback(() => {
    clearToken()
    setTokenState(null)
    applyUser(null)
    navigate('/')
  }, [applyUser, navigate])

  const value = useMemo(
    () => ({
      user, token, loading,
      isAuthenticated: !!user && !!token,
      isAdmin: user?.rol === 'admin',
      login, register, logout, refreshProfile,
    }),
    [user, token, loading, login, register, logout, refreshProfile],
  )
  return <Ctx.Provider value={value}>{children}</Ctx.Provider>
}
