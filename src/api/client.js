// Cliente HTTP de la API. VITE_API_URL es el ORIGEN del backend (sin /api), p. ej. http://localhost:8000
const RAW = (import.meta.env.VITE_API_URL ?? '').trim().replace(/\/+$/, '')

export const API_URL = RAW
export const API_ENABLED = RAW !== '' // sin URL configurada el sitio funciona en modo demo, sin red

const TOKEN_KEY = 'galeria_token'
export const getToken = () => {
  try { return localStorage.getItem(TOKEN_KEY) } catch { return null }
}
export const setToken = (t) => {
  try { localStorage.setItem(TOKEN_KEY, t) } catch { /* modo privado */ }
}
export const clearToken = () => {
  try { localStorage.removeItem(TOKEN_KEY) } catch { /* modo privado */ }
}

export class ApiError extends Error {
  constructor(status, detail) {
    super(typeof detail === 'string' ? detail : `HTTP ${status}`)
    this.status = status // 0 = sin conexión / tiempo agotado
    this.detail = detail
  }
}

async function request(method, path, { json, form, timeoutMs = 30000, silent401 = false } = {}) {
  const headers = {}
  const token = getToken()
  if (token) headers.Authorization = `Bearer ${token}`

  let body
  if (form) body = form // FormData: el navegador pone el Content-Type con su boundary
  else if (json !== undefined) {
    headers['Content-Type'] = 'application/json'
    body = JSON.stringify(json)
  }

  const ctrl = new AbortController()
  const timer = setTimeout(() => ctrl.abort(), timeoutMs)
  let res
  try {
    res = await fetch(`${RAW}/api${path}`, { method, headers, body, signal: ctrl.signal })
  } catch {
    throw new ApiError(0, 'network') // servidor apagado, CORS bloqueado, sin internet o timeout
  } finally {
    clearTimeout(timer)
  }

  if (res.status === 204) return null
  let data = null
  try { data = await res.json() } catch { /* respuesta sin JSON */ }

  if (!res.ok) {
    // 401 con un token guardado = sesión vencida: se limpia y se avisa a AuthContext
    if (res.status === 401 && token) {
      clearToken()
      if (!silent401) window.dispatchEvent(new Event('auth:expired'))
    }
    throw new ApiError(res.status, data?.detail ?? null)
  }
  return data
}

export const apiGet = (path, opts) => request('GET', path, opts)
export const apiPost = (path, json, opts) => request('POST', path, { ...opts, json })
export const apiPut = (path, json, opts) => request('PUT', path, { ...opts, json })
export const apiPatch = (path, json, opts) => request('PATCH', path, { ...opts, json })
export const apiDelete = (path, opts) => request('DELETE', path, opts)
export const apiPostForm = (path, form, opts) => request('POST', path, { timeoutMs: 60000, ...opts, form })
export const apiPutForm = (path, form, opts) => request('PUT', path, { timeoutMs: 60000, ...opts, form })

// Convierte un error de la API en una clave de traducción (el backend responde en español).
export function errorKey(err, ctx = '') {
  const s = err?.status
  if (s === 0) return 'error.network'
  if (s === 401) return ctx === 'login' ? 'error.credentials' : 'auth.sessionExpired'
  if (s === 403) return ctx === 'login' ? 'error.deactivated' : 'error.forbidden'
  if (s === 404) return 'error.notFound'
  if (s === 409) return ctx === 'register' ? 'error.emailTaken' : 'error.conflict'
  if (s === 413) return 'error.tooLarge'
  if (s === 400) return ctx === 'image' ? 'error.badImage' : 'error.invalid'
  if (s === 422) return 'error.invalid'
  if (s === 429) return 'error.rateLimit'
  return 'error.generic'
}
