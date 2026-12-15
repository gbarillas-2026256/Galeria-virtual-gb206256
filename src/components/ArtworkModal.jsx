import { useEffect, useRef } from 'react'
import { useI18n } from '../context/I18nContext'
import { useGalleryData } from '../data/useGalleryData'
import T from './T'
import TLink from './TLink'
import TypeBadge from './TypeBadge'

export default function ArtworkModal({ artwork: a, artist: artistProp, onClose }) {
  const { L } = useI18n()
  const { artistById } = useGalleryData()
  const artist = artistProp ?? artistById[a.artistId]
  const closeRef = useRef(null)

  useEffect(() => {
    const onKey = (e) => e.key === 'Escape' && onClose()
    document.addEventListener('keydown', onKey)
    const prev = document.body.style.overflow
    document.body.style.overflow = 'hidden'
    closeRef.current?.focus()
    return () => {
      document.removeEventListener('keydown', onKey)
      document.body.style.overflow = prev
    }
  }, [onClose])

  const rows = [
    ['modal.origin', L(a.origin)],
    ['modal.technique', L(a.technique)],
    ['modal.year', a.year],
    ['modal.size', a.size],
    ['modal.credits', L(a.credits)],
  ]

  return (
    <div
      className="fixed inset-0 z-50 flex items-center justify-center bg-black/80 p-3 backdrop-blur-sm"
      onClick={onClose}
    >
      <div
        role="dialog"
        aria-modal="true"
        aria-label={L(a.title)}
        onClick={(e) => e.stopPropagation()}
        className="hud grid max-h-[92vh] w-full max-w-4xl overflow-y-auto bg-panel md:grid-cols-[250px_1fr]"
      >
        {/* Izquierda: artista, centrado */}
        <aside className="flex flex-col items-center justify-center gap-3 border-b border-nerv/30 p-6 text-center md:border-b-0 md:border-r">
          <img
            src={artist.avatar}
            alt={artist.name}
            className="h-32 w-32 rounded-full border-2 border-nerv object-cover shadow-[0_0_24px_rgba(239,64,54,.45)] md:h-40 md:w-40"
          />
          <p className="title-tech text-sm text-white">{artist.name}</p>
          <p className="text-xs text-silver/70">{L(artist.location)}</p>
          <TLink to={`/artista/${artist.id}`} className="btn text-xs">
            <T k="modal.viewArtist" />
          </TLink>
        </aside>

        {/* Derecha: información, centrada */}
        <section className="space-y-4 p-6">
          <div className="flex items-start justify-between gap-3">
            <div>
              <p className="text-xs text-nerv">#{String(a.no).padStart(3, '0')}</p>
              <h2 className="title-rex text-xl text-white md:text-2xl">{L(a.title)}</h2>
              <div className="mt-2"><TypeBadge type={a.type} /></div>
            </div>
            <button
              ref={closeRef}
              type="button"
              onClick={onClose}
              aria-label="Cerrar / Close"
              className="border border-nerv/60 px-2 py-1 text-nerv hover:bg-nerv hover:text-black"
            >
              ✕
            </button>
          </div>

          <img src={a.image} alt={L(a.title)} className="mx-auto max-h-56 w-auto border border-nerv/30 object-contain" />

          <dl className="grid gap-x-4 gap-y-2 text-sm sm:grid-cols-[130px_1fr]">
            {rows.filter(([, v]) => v !== null && v !== undefined && v !== '').map(([k, v]) => (
              <div key={k} className="contents">
                <T k={k} as="dt" className="text-xs uppercase tracking-widest text-nerv" />
                <dd className="text-silver">{v}</dd>
              </div>
            ))}
            {a.references.length > 0 && (
              <>
                <T k="modal.references" as="dt" className="text-xs uppercase tracking-widest text-nerv" />
                <dd className="flex flex-wrap gap-2">
                  {a.references.map((r) => (
                    <span key={r} className="border border-silver/30 px-2 py-0.5 text-xs">{r}</span>
                  ))}
                </dd>
              </>
            )}
            {L(a.description) && (
              <>
                <T k="modal.description" as="dt" className="text-xs uppercase tracking-widest text-nerv" />
                <dd className="text-silver">{L(a.description)}</dd>
              </>
            )}
            {a.instagram && (
              <>
                <T k="modal.instagram" as="dt" className="text-xs uppercase tracking-widest text-nerv" />
                <dd><a href={a.instagram} target="_blank" rel="noreferrer" className="underline hover:text-nerv">Instagram ↗</a></dd>
              </>
            )}
            {artist.socials.length > 0 && (
              <>
                <T k="modal.socials" as="dt" className="text-xs uppercase tracking-widest text-nerv" />
                <dd className="flex flex-wrap gap-3">
                  {artist.socials.map((s) => (
                    <a key={s.label + s.url} href={s.url} target="_blank" rel="noreferrer" className="underline hover:text-nerv">
                      {s.label} ↗
                    </a>
                  ))}
                </dd>
              </>
            )}
          </dl>
        </section>
      </div>
    </div>
  )
}
