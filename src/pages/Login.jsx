import { useEffect, useRef, useState } from 'react'
import { useLocation, useNavigate } from 'react-router-dom'
import { errorKey } from '../api/client'
import T from '../components/T'
import TLink from '../components/TLink'
import { useAuth } from '../context/AuthContext'
import { useI18n } from '../context/I18nContext'
import { useGo } from '../context/NavContext'

const field = 'mt-1 w-full border border-nerv/40 bg-carbon px-3 py-2 text-white focus:border-nerv focus:outline-none'

export default function Login() {
  const { login, isAuthenticated } = useAuth()
  const { t } = useI18n()
  const go = useGo()
  const navigate = useNavigate()
  const { state } = useLocation()
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState(state?.expired ? 'auth.sessionExpired' : null)
  const justLoggedIn = useRef(false)

  // Si ya había sesión al abrir /login, no tiene sentido mostrar el formulario
  useEffect(() => {
    if (isAuthenticated && !justLoggedIn.current) navigate('/galeria', { replace: true })
  }, [isAuthenticated, navigate])

  const submit = async (e) => {
    e.preventDefault()
    setBusy(true)
    setError(null)
    try {
      justLoggedIn.current = true
      await login(email.trim(), password)
      go(state?.from || '/galeria') // con la transición Bakugan
    } catch (err) {
      justLoggedIn.current = false
      setError(errorKey(err, 'login'))
      setBusy(false)
    }
  }

  return (
    <section className="mx-auto max-w-md px-4 py-12">
      <T k="auth.loginTitle" as="h1" className="title-rex block text-3xl text-white" />
      <form onSubmit={submit} className="hud mt-6 space-y-4 p-6">
        <label className="block text-xs uppercase tracking-widest"><T k="auth.email" />
          <input type="email" required autoComplete="email" value={email} onChange={(e) => setEmail(e.target.value)} className={field} />
        </label>
        <label className="block text-xs uppercase tracking-widest"><T k="auth.password" />
          <input type="password" required autoComplete="current-password" value={password} onChange={(e) => setPassword(e.target.value)} className={field} />
        </label>
        {error && <p role="alert" className="border border-nerv/60 bg-nerv/10 px-3 py-2 text-sm text-white">{t(error)}</p>}
        <button type="submit" disabled={busy} className="btn btn-solid w-full disabled:opacity-50">
          <T k={busy ? 'auth.working' : 'auth.login'} />
        </button>
        <p className="text-center text-xs text-silver/70">
          <T k="auth.noAccount" /> <TLink to="/register" className="underline hover:text-nerv"><T k="auth.register" /></TLink>
        </p>
      </form>
    </section>
  )
}
