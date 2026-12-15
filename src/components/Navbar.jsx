import { useEffect, useRef, useState } from 'react'
import { useLocation } from 'react-router-dom'
import { API_ENABLED } from '../api/client'
import { useAuth } from '../context/AuthContext'
import LanguageToggle from './LanguageToggle'
import T from './T'
import TLink from './TLink'

const links = [
  ['/', 'nav.home'],
  ['/galeria', 'nav.gallery'],
  ['/artista', 'nav.artist'],
  ['/perfil', 'nav.profile'],
  ['/contacto', 'nav.contact'],
]

// Menú de cuenta de escritorio (desplegable)
function AccountMenu({ items, onLogout, name }) {
  const [open, setOpen] = useState(false)
  const ref = useRef(null)
  const { pathname } = useLocation()

  useEffect(() => setOpen(false), [pathname])
  useEffect(() => {
    if (!open) return undefined
    const onDown = (e) => { if (!ref.current?.contains(e.target)) setOpen(false) }
    const onKey = (e) => e.key === 'Escape' && setOpen(false)
    document.addEventListener('mousedown', onDown)
    document.addEventListener('keydown', onKey)
    return () => { document.removeEventListener('mousedown', onDown); document.removeEventListener('keydown', onKey) }
  }, [open])

  return (
    <div ref={ref} className="relative">
      <button type="button" aria-expanded={open} aria-haspopup="menu" onClick={() => setOpen((o) => !o)}
        className="max-w-[160px] truncate border border-nerv/50 px-3 py-1 text-xs uppercase tracking-widest text-silver hover:text-white">
        {name} ▾
      </button>
      {open && (
        <div role="menu" className="absolute right-0 mt-2 w-48 border border-nerv/50 bg-carbon py-1 shadow-lg">
          {items.map(([to, k]) => (
            <TLink key={to} to={to} role="menuitem" className="block px-4 py-2 text-xs uppercase tracking-widest text-silver hover:bg-nerv hover:text-black">
              <T k={k} />
            </TLink>
          ))}
          <button type="button" role="menuitem" onClick={onLogout}
            className="block w-full px-4 py-2 text-left text-xs uppercase tracking-widest text-silver hover:bg-nerv hover:text-black">
            <T k="nav.logout" />
          </button>
        </div>
      )}
    </div>
  )
}

export default function Navbar() {
  const { pathname } = useLocation()
  const { user, isAuthenticated, isAdmin, logout } = useAuth()
  const [open, setOpen] = useState(false)
  const active = (to) => (to === '/artista' ? pathname.startsWith('/artista') : pathname === to)

  const accountItems = [['/subir', 'nav.upload'], ['/mis-obras', 'nav.mine'], ...(isAdmin ? [['/admin', 'nav.admin']] : [])]
  const showAuth = API_ENABLED // sin backend configurado no hay cuentas

  return (
    <header className="sticky top-0 z-40 border-b border-nerv/40 bg-carbon/90 backdrop-blur">
      <div className="mx-auto flex max-w-6xl items-center justify-between gap-4 px-4 py-3">
        <TLink to="/" className="title-rex text-sm text-white md:text-base">
          <span className="text-nerv">▌</span> Galería <span className="text-nerv">//</span> CHAOS
          <span className="ml-2 animate-blink text-nerv">●</span>
        </TLink>

        <nav className="hidden items-center gap-6 lg:flex" aria-label="Principal">
          {links.map(([to, k]) => (
            <TLink key={to} to={to}
              className={`text-xs uppercase tracking-widest transition hover:text-white ${active(to) ? 'border-b border-nerv text-white' : 'text-silver/80'}`}>
              <T k={k} />
            </TLink>
          ))}
        </nav>

        <div className="flex items-center gap-3">
          {showAuth && (
            <div className="hidden items-center gap-3 lg:flex">
              {isAuthenticated ? (
                <AccountMenu items={accountItems} onLogout={logout} name={user.nombre} />
              ) : (
                <>
                  <TLink to="/login" className="text-xs uppercase tracking-widest text-silver/80 hover:text-white"><T k="nav.login" /></TLink>
                  <TLink to="/register" className="btn px-3 py-1 text-xs"><T k="nav.register" /></TLink>
                </>
              )}
            </div>
          )}
          <LanguageToggle />
          <button type="button" className="border border-nerv/50 px-2 py-1 text-nerv lg:hidden" aria-expanded={open} aria-label="Menu" onClick={() => setOpen((o) => !o)}>
            ☰
          </button>
        </div>
      </div>

      {open && (
        <nav className="border-t border-nerv/30 lg:hidden" aria-label="Móvil">
          {[...links, ...(showAuth && isAuthenticated ? accountItems : []), ...(showAuth && !isAuthenticated ? [['/login', 'nav.login'], ['/register', 'nav.register']] : [])].map(([to, k]) => (
            <TLink key={to} to={to} onClick={() => setOpen(false)}
              className={`block px-4 py-3 text-sm uppercase tracking-widest ${active(to) ? 'text-nerv' : 'text-silver'}`}>
              <T k={k} />
            </TLink>
          ))}
          {showAuth && isAuthenticated && (
            <button type="button" onClick={() => { setOpen(false); logout() }} className="block w-full px-4 py-3 text-left text-sm uppercase tracking-widest text-silver">
              <T k="nav.logout" />
            </button>
          )}
        </nav>
      )}
    </header>
  )
}
