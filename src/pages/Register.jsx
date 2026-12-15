import { useEffect, useRef, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { errorKey } from '../api/client'
import T from '../components/T'
import TLink from '../components/TLink'
import { useAuth } from '../context/AuthContext'
import { useI18n } from '../context/I18nContext'
import { useGo } from '../context/NavContext'

const field = 'mt-1 w-full border border-nerv/40 bg-carbon px-3 py-2 text-white focus:border-nerv focus:outline-none'

export default function Register() {
  const { register, isAuthenticated } = useAuth()
  const { t } = useI18n()
  const go = useGo()
  const navigate = useNavigate()
  const [form, setForm] = useState({ nombre: '', email: '', password: '' })
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState(null)
  const justRegistered = useRef(false)

  useEffect(() => {
    if (isAuthenticated && !justRegistered.current) navigate('/galeria', { replace: true })
  }, [isAuthenticated, navigate])

  const upd = (k) => (e) => setForm((p) => ({ ...p, [k]: e.target.value }))

  const submit = async (e) => {
    e.preventDefault()
    setBusy(true)
    setError(null)
    try {
      justRegistered.current = true
      await register({ nombre: form.nombre.trim(), email: form.email.trim(), password: form.password })
      go('/galeria')
    } catch (err) {
      justRegistered.current = false
      setError(errorKey(err, 'register'))
      setBusy(false)
    }
  }

  return (
    <section className="mx-auto max-w-md px-4 py-12">
      <T k="auth.registerTitle" as="h1" className="title-rex block text-3xl text-white" />
      <form onSubmit={submit} className="hud mt-6 space-y-4 p-6">
        <label className="block text-xs uppercase tracking-widest"><T k="auth.name" />
          <input required maxLength={80} autoComplete="name" value={form.nombre} onChange={upd('nombre')} className={field} />
        </label>
        <label className="block text-xs uppercase tracking-widest"><T k="auth.email" />
          <input type="email" required autoComplete="email" value={form.email} onChange={upd('email')} className={field} />
        </label>
        <label className="block text-xs uppercase tracking-widest"><T k="auth.password" />
          <input type="password" required minLength={8} maxLength={64} autoComplete="new-password" value={form.password} onChange={upd('password')} className={field} />
          <T k="auth.passwordHint" as="span" className="mt-1 block normal-case tracking-normal text-silver/60" />
        </label>
        {error && <p role="alert" className="border border-nerv/60 bg-nerv/10 px-3 py-2 text-sm text-white">{t(error)}</p>}
        <button type="submit" disabled={busy} className="btn btn-solid w-full disabled:opacity-50">
          <T k={busy ? 'auth.working' : 'auth.register'} />
        </button>
        <p className="text-center text-xs text-silver/70">
          <T k="auth.haveAccount" /> <TLink to="/login" className="underline hover:text-nerv"><T k="auth.login" /></TLink>
        </p>
      </form>
    </section>
  )
}
