import { useState } from 'react'
import { useLocation } from 'react-router-dom'
import TLink from './TLink'
import T from './T'
import LanguageToggle from './LanguageToggle'

const links = [
  ['/', 'nav.home'],
  ['/galeria', 'nav.gallery'],
  ['/artista/nadia-ixchel', 'nav.artist'],
  ['/perfil', 'nav.profile'],
  ['/contacto', 'nav.contact'],
]

export default function Navbar() {
  const { pathname } = useLocation()
  const [open, setOpen] = useState(false)
  const active = (to) => (to.startsWith('/artista') ? pathname.startsWith('/artista') : pathname === to)

  return (
    <header className="sticky top-0 z-40 border-b border-nerv/40 bg-carbon/90 backdrop-blur">
      <div className="mx-auto flex max-w-6xl items-center justify-between gap-4 px-4 py-3">
        <TLink to="/" className="title-rex text-sm text-white md:text-base">
          <span className="text-nerv">▌</span> Galería <span className="text-nerv">//</span> CHAOS
          <span className="ml-2 animate-blink text-nerv">●</span>
        </TLink>

        <nav className="hidden items-center gap-6 md:flex" aria-label="Principal">
          {links.map(([to, k]) => (
            <TLink
              key={to}
              to={to}
              className={`text-xs uppercase tracking-widest transition hover:text-white ${
                active(to) ? 'border-b border-nerv text-white' : 'text-silver/80'
              }`}
            >
              <T k={k} />
            </TLink>
          ))}
        </nav>

        <div className="flex items-center gap-3">
          <LanguageToggle />
          <button
            type="button"
            className="border border-nerv/50 px-2 py-1 text-nerv md:hidden"
            aria-expanded={open}
            aria-label="Menu"
            onClick={() => setOpen((o) => !o)}
          >
            ☰
          </button>
        </div>
      </div>

      {open && (
        <nav className="border-t border-nerv/30 md:hidden" aria-label="Móvil">
          {links.map(([to, k]) => (
            <TLink
              key={to}
              to={to}
              onClick={() => setOpen(false)}
              className={`block px-4 py-3 text-sm uppercase tracking-widest ${active(to) ? 'text-nerv' : 'text-silver'}`}
            >
              <T k={k} />
            </TLink>
          ))}
        </nav>
      )}
    </header>
  )
}
