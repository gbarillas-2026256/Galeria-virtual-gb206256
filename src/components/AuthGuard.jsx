import { Navigate, useLocation } from 'react-router-dom'
import { API_ENABLED } from '../api/client'
import { useAuth } from '../context/AuthContext'
import LoadingPanel from './LoadingPanel'

// Rutas que necesitan sesión. Sin backend configurado no hay cuentas: vuelve al inicio.
export function RequireAuth({ children }) {
  const { isAuthenticated, loading } = useAuth()
  const location = useLocation()
  if (!API_ENABLED) return <Navigate to="/" replace />
  if (loading) return <LoadingPanel />
  if (!isAuthenticated) return <Navigate to="/login" replace state={{ from: location.pathname }} />
  return children
}

// Rutas por rol: <RequireRole role="admin">…</RequireRole>
export function RequireRole({ role, roles, children }) {
  const { user } = useAuth()
  const allowed = roles ?? [role]
  return (
    <RequireAuth>
      {allowed.includes(user?.rol) ? children : <Navigate to="/" replace />}
    </RequireAuth>
  )
}
