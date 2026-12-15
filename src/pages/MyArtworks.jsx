import { useCallback, useEffect, useState } from 'react'
import { apiDelete, apiGet, apiPutForm, errorKey } from '../api/client'
import ArtworkForm from '../components/ArtworkForm'
import ArtworkModal from '../components/ArtworkModal'
import LoadingPanel from '../components/LoadingPanel'
import T from '../components/T'
import TLink from '../components/TLink'
import { useI18n } from '../context/I18nContext'
import { adaptArtist, adaptArtwork, mediaUrl } from '../data/adapters'
import { useGalleryData } from '../data/useGalleryData'

export const ESTADO_COLOR = { pendiente: '#FACC15', aprobada: '#9EF01A', rechazada: '#EF4036', borrada: '#94A3B8' }

export function EstadoBadge({ estado }) {
  const c = ESTADO_COLOR[estado]
  return (
    <span className="inline-block border px-2 py-0.5 text-[11px] uppercase tracking-wider" style={{ color: c, borderColor: c, background: `${c}22` }}>
      <T k={`estado.${estado}`} />
    </span>
  )
}

function EditModal({ obra, onClose, onSaved }) {
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState(null)

  const submit = async (fd) => {
    if ([...fd.keys()].length === 0) return onClose() // no cambió nada
    setBusy(true)
    setError(null)
    try {
      onSaved(await apiPutForm(`/artworks/${obra.id}`, fd))
    } catch (err) {
      setError(errorKey(err, 'image'))
      setBusy(false)
    }
    return undefined
  }

  return (
    <div className="fixed inset-0 z-50 overflow-y-auto bg-black/80 p-3 backdrop-blur-sm" onClick={onClose}>
      <div role="dialog" aria-modal="true" className="mx-auto my-6 max-w-6xl bg-carbon p-4" onClick={(e) => e.stopPropagation()}>
        <div className="mb-4 flex items-center justify-between">
          <T k="upload.editTitle" as="h2" className="title-rex text-2xl text-white" />
          <button type="button" onClick={onClose} aria-label="Cerrar / Close" className="border border-nerv/60 px-2 py-1 text-nerv hover:bg-nerv hover:text-black">✕</button>
        </div>
        <ArtworkForm mode="edit" initial={obra} busy={busy} error={error} onSubmit={submit} />
      </div>
    </div>
  )
}

export default function MyArtworks() {
  const { L } = useI18n()
  const { refresh } = useGalleryData()
  const [items, setItems] = useState(null)
  const [error, setError] = useState(null)
  const [detail, setDetail] = useState(null)
  const [editing, setEditing] = useState(null)
  const [confirmId, setConfirmId] = useState(null)

  const load = useCallback(async () => {
    try {
      setItems(await apiGet('/me/artworks', { timeoutMs: 90000 }))
      setError(null)
    } catch (err) {
      setError(errorKey(err))
    }
  }, [])
  useEffect(() => { load() }, [load])

  const remove = async (o) => {
    if (confirmId !== o.id) { setConfirmId(o.id); return }
    try {
      await apiDelete(`/artworks/${o.id}`)
      setConfirmId(null)
      await load()
      if (o.estado === 'aprobada') refresh()
    } catch (err) {
      setError(errorKey(err))
    }
  }

  const saved = (updated) => {
    setItems((list) => list.map((x) => (x.id === updated.id ? updated : x)))
    setEditing(null)
    refresh()
  }

  return (
    <section className="mx-auto max-w-5xl px-4 py-10">
      <T k="my.title" as="h1" className="title-rex block text-3xl text-white md:text-4xl" />
      {error && <p role="alert" className="mt-4 border border-nerv/60 bg-nerv/10 px-3 py-2 text-sm text-white"><T k={error} /></p>}
      {items === null && !error && <LoadingPanel />}
      {items?.length === 0 && (
        <div className="hud mt-6 space-y-4 p-6">
          <T k="my.empty" as="p" />
          <TLink to="/subir" className="btn btn-solid"><T k="my.uploadFirst" /></TLink>
        </div>
      )}
      <ul className="mt-6 space-y-3">
        {items?.map((o) => (
          <li key={o.id} className="hud flex flex-wrap items-center gap-4 p-3">
            <img src={mediaUrl(o.miniatura_url || o.imagen_url)} alt="" className="h-24 w-20 border border-nerv/30 object-cover" />
            <div className="min-w-0 flex-1 space-y-1">
              <p className="title-tech text-xs text-white">{L(o.titulo)}</p>
              <div className="flex flex-wrap items-center gap-2 text-xs">
                <EstadoBadge estado={o.estado} />
                {o.numero != null && <span className="text-nerv">#{String(o.numero).padStart(3, '0')}</span>}
                {o.destacada && <span className="text-eva-green">★ <T k="admin.featured" /></span>}
              </div>
              {o.estado === 'rechazada' && o.motivo_rechazo && (
                <p className="text-xs text-silver/80"><T k="my.reason" />: {o.motivo_rechazo}</p>
              )}
            </div>
            <div className="flex flex-wrap gap-2 text-xs">
              <button type="button" className="btn px-3 py-1 text-xs" onClick={() => setDetail(o)}><T k="my.details" /></button>
              <button type="button" className="btn px-3 py-1 text-xs" onClick={() => setEditing(o)}><T k="my.edit" /></button>
              <button type="button" className="btn px-3 py-1 text-xs" onClick={() => remove(o)}>
                <T k={confirmId === o.id ? 'my.confirmDelete' : 'my.delete'} />
              </button>
            </div>
          </li>
        ))}
      </ul>
      {detail && <ArtworkModal artwork={adaptArtwork(detail)} artist={adaptArtist(detail.artista)} onClose={() => setDetail(null)} />}
      {editing && <EditModal obra={editing} onClose={() => setEditing(null)} onSaved={saved} />}
    </section>
  )
}
