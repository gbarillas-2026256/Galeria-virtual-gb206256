import { useCallback, useEffect, useState } from 'react'
import { apiDelete, apiGet, apiPatch, errorKey } from '../api/client'
import ArtworkModal from '../components/ArtworkModal'
import LoadingPanel from '../components/LoadingPanel'
import T from '../components/T'
import { useAuth } from '../context/AuthContext'
import { useI18n } from '../context/I18nContext'
import { adaptArtist, adaptArtwork, mediaUrl } from '../data/adapters'
import { useGalleryData } from '../data/useGalleryData'
import { EstadoBadge } from './MyArtworks'

const ESTADOS = ['pendiente', 'aprobada', 'rechazada', 'borrada']
const ROLES = ['usuario', 'artista', 'admin']
const sel = 'border border-nerv/40 bg-carbon px-2 py-1 text-sm text-white focus:border-nerv focus:outline-none'

function ArtworkRow({ o, busy, onApprove, onReject, onFeature, onDelete, onView }) {
  const { L } = useI18n()
  const [rejecting, setRejecting] = useState(false)
  const [reason, setReason] = useState('')
  const [confirmDelete, setConfirmDelete] = useState(false)
  const btn = 'btn px-3 py-1 text-xs disabled:opacity-40'

  return (
    <li className="hud flex flex-wrap items-start gap-4 p-3">
      <img src={mediaUrl(o.miniatura_url || o.imagen_url)} alt="" className="h-24 w-20 border border-nerv/30 object-cover" />
      <div className="min-w-0 flex-1 space-y-1">
        <p className="title-tech text-xs text-white">{L(o.titulo)}</p>
        <p className="text-xs text-silver/70"><T k="admin.by" /> {o.artista.nombre}</p>
        <div className="flex flex-wrap items-center gap-2 text-xs">
          <EstadoBadge estado={o.estado} />
          {o.numero != null && <span className="text-nerv">#{String(o.numero).padStart(3, '0')}</span>}
          {o.destacada && <span className="text-eva-green">★ <T k="admin.featured" /></span>}
        </div>
        {rejecting && (
          <div className="mt-2 space-y-2">
            <input className={`${sel} w-full`} maxLength={500} value={reason} onChange={(e) => setReason(e.target.value)} placeholder="…" aria-label="Motivo" />
            <T k="admin.rejectReason" as="p" className="text-[11px] text-silver/60" />
            <div className="flex gap-2">
              <button type="button" className={btn} disabled={busy} onClick={() => { onReject(o, reason.trim() || null); setRejecting(false); setReason('') }}>
                <T k="admin.confirmReject" />
              </button>
              <button type="button" className="underline text-xs" onClick={() => setRejecting(false)}><T k="common.cancel" /></button>
            </div>
          </div>
        )}
      </div>
      <div className="flex flex-wrap gap-2">
        <button type="button" className={btn} onClick={() => onView(o)}><T k="admin.view" /></button>
        {o.estado !== 'borrada' && o.estado !== 'aprobada' && (
          <button type="button" className={btn} disabled={busy} onClick={() => onApprove(o)}><T k="admin.approve" /></button>
        )}
        {o.estado !== 'borrada' && o.estado !== 'rechazada' && (
          <button type="button" className={btn} disabled={busy} onClick={() => setRejecting(true)}><T k="admin.reject" /></button>
        )}
        {o.estado !== 'borrada' && (
          <button type="button" className={btn} disabled={busy} onClick={() => onFeature(o)}>
            <T k={o.destacada ? 'admin.unfeature' : 'admin.feature'} />
          </button>
        )}
        {o.estado !== 'borrada' && (
          <button type="button" className={btn} disabled={busy} onClick={() => (confirmDelete ? onDelete(o) : setConfirmDelete(true))}>
            <T k={confirmDelete ? 'my.confirmDelete' : 'admin.delete'} />
          </button>
        )}
      </div>
    </li>
  )
}

function UsersTab({ onError }) {
  const { t } = useI18n()
  const { user: me } = useAuth()
  const [users, setUsers] = useState(null)

  const load = useCallback(async () => {
    try { setUsers(await apiGet('/admin/users')); onError(null) } catch (e) { onError(errorKey(e)) }
  }, [onError])
  useEffect(() => { load() }, [load])

  const patch = async (u, body) => {
    try { await apiPatch(`/admin/users/${u.id}`, body); await load() } catch (e) { onError(errorKey(e)) }
  }

  if (!users) return <LoadingPanel />
  return (
    <div className="mt-4 overflow-x-auto">
      <table className="w-full min-w-[560px] border-collapse text-left text-sm">
        <thead className="text-xs uppercase tracking-widest text-nerv">
          <tr>
            <th className="p-2"><T k="admin.user" /></th><th className="p-2"><T k="admin.role" /></th>
            <th className="p-2"><T k="admin.works" /></th><th className="p-2"><T k="admin.active" /></th>
          </tr>
        </thead>
        <tbody>
          {users.map((u) => {
            const self = u.id === me?.id
            return (
              <tr key={u.id} className="border-t border-nerv/20">
                <td className="p-2">
                  <p className="text-white">{u.nombre} {self && <span className="text-silver/60"><T k="admin.you" /></span>}</p>
                  <p className="text-xs text-silver/60">{u.email}</p>
                </td>
                <td className="p-2">
                  <select className={sel} value={u.rol} disabled={self} onChange={(e) => patch(u, { rol: e.target.value })} aria-label="Rol">
                    {ROLES.map((r) => <option key={r} value={r}>{t(`role.${r}`)}</option>)}
                  </select>
                </td>
                <td className="p-2">{u.obras_total}</td>
                <td className="p-2">
                  <button type="button" disabled={self} className="btn px-3 py-1 text-xs disabled:opacity-40" onClick={() => patch(u, { activo: !u.activo })}>
                    <T k={u.activo ? 'admin.deactivate' : 'admin.activate'} />
                  </button>
                </td>
              </tr>
            )
          })}
        </tbody>
      </table>
    </div>
  )
}

export default function Admin() {
  const { t } = useI18n()
  const { refresh } = useGalleryData()
  const [tab, setTab] = useState('pending')
  const [estado, setEstado] = useState('')
  const [items, setItems] = useState(null)
  const [error, setError] = useState(null)
  const [busy, setBusy] = useState(false)
  const [detail, setDetail] = useState(null)

  const load = useCallback(async () => {
    if (tab === 'users') return
    const q = tab === 'pending' ? 'pendiente' : estado
    try {
      setItems(await apiGet(`/admin/artworks${q ? `?estado=${q}` : ''}`, { timeoutMs: 90000 }))
      setError(null)
    } catch (e) {
      setError(errorKey(e))
    }
  }, [tab, estado])

  useEffect(() => { setItems(null); load() }, [load])

  // Ejecuta una acción, recarga la lista y la galería pública
  const act = async (fn) => {
    setBusy(true)
    try { await fn(); await load(); refresh() } catch (e) { setError(errorKey(e)) } finally { setBusy(false) }
  }
  const approve = (o) => act(() => apiPatch(`/admin/artworks/${o.id}/approve`, { aprobada: true }))
  const reject = (o, motivo) => act(() => apiPatch(`/admin/artworks/${o.id}/approve`, { aprobada: false, motivo_rechazo: motivo }))
  const feature = (o) => act(() => apiPatch(`/admin/artworks/${o.id}/feature`, { destacada: !o.destacada }))
  const remove = (o) => act(() => apiDelete(`/artworks/${o.id}`))

  const tabBtn = (id, key) => (
    <button
      type="button" onClick={() => setTab(id)} aria-pressed={tab === id}
      className={`border px-4 py-2 text-xs uppercase tracking-widest ${tab === id ? 'border-nerv bg-nerv text-black' : 'border-nerv/40 hover:text-white'}`}
    >
      <T k={key} />
    </button>
  )

  return (
    <section className="mx-auto max-w-5xl px-4 py-10">
      <T k="admin.title" as="h1" className="title-rex block text-3xl text-white md:text-4xl" />
      <div className="mt-6 flex flex-wrap items-center gap-2">
        {tabBtn('pending', 'admin.tabPending')}
        {tabBtn('all', 'admin.tabAll')}
        {tabBtn('users', 'admin.tabUsers')}
        {tab === 'all' && (
          <label className="ml-auto flex items-center gap-2 text-xs uppercase tracking-widest text-silver/70">
            <T k="admin.filter" />
            <select className={sel} value={estado} onChange={(e) => setEstado(e.target.value)}>
              <option value="">{t('gallery.all')}</option>
              {ESTADOS.map((e) => <option key={e} value={e}>{t(`estado.${e}`)}</option>)}
            </select>
          </label>
        )}
      </div>
      {error && <p role="alert" className="mt-4 border border-nerv/60 bg-nerv/10 px-3 py-2 text-sm text-white"><T k={error} /></p>}

      {tab === 'users' ? <UsersTab onError={setError} /> : (
        <>
          {items === null && !error && <LoadingPanel />}
          {items?.length === 0 && <T k={tab === 'pending' ? 'admin.noPending' : 'admin.noWorks'} as="p" className="mt-8 text-center text-silver/70" />}
          <ul className="mt-4 space-y-3">
            {items?.map((o) => (
              <ArtworkRow key={o.id} o={o} busy={busy} onApprove={approve} onReject={reject} onFeature={feature} onDelete={remove} onView={setDetail} />
            ))}
          </ul>
        </>
      )}
      {detail && <ArtworkModal artwork={adaptArtwork(detail)} artist={adaptArtist(detail.artista)} onClose={() => setDetail(null)} />}
    </section>
  )
}
