import { useState } from 'react'
import { apiPatch, apiPostForm, errorKey } from '../api/client'
import { useAuth } from '../context/AuthContext'
import { useI18n } from '../context/I18nContext'
import { initialsAvatar, mediaUrl } from '../data/adapters'
import { useGalleryData } from '../data/useGalleryData'
import T from './T'

const inputCls = 'mt-1 w-full border border-nerv/40 bg-carbon px-3 py-2 text-white focus:border-nerv focus:outline-none'
const isUrl = (s) => /^https?:\/\//i.test(s)
const OK_TYPES = ['image/jpeg', 'image/png', 'image/webp']

// Perfil público del artista: avatar, biografía, ubicación e enlaces
export default function ProfileEditor() {
  const { user, refreshProfile } = useAuth()
  const { refresh } = useGalleryData()
  const { t } = useI18n()
  const [f, setF] = useState({
    bio_es: user.bio?.es ?? '', bio_en: user.bio?.en ?? '',
    ubicacion_es: user.ubicacion?.es ?? '', ubicacion_en: user.ubicacion?.en ?? '',
    instagram: user.instagram ?? '',
  })
  const [socials, setSocials] = useState(() => {
    const rows = (user.redes_sociales ?? []).map((r) => ({ ...r }))
    while (rows.length < 3) rows.push({ label: '', url: '' })
    return rows
  })
  const [busy, setBusy] = useState(false)
  const [msg, setMsg] = useState(null) // { ok: bool, key }

  const upd = (k) => (e) => setF((p) => ({ ...p, [k]: e.target.value }))
  const updSocial = (i, k) => (e) => setSocials((rows) => rows.map((r, j) => (j === i ? { ...r, [k]: e.target.value } : r)))

  const save = async (e) => {
    e.preventDefault()
    const links = socials.map((r) => ({ label: r.label.trim(), url: r.url.trim() })).filter((r) => r.label || r.url)
    if ((f.instagram.trim() && !isUrl(f.instagram.trim())) || links.some((r) => !r.label || !isUrl(r.url))) {
      return setMsg({ ok: false, key: 'upload.urlInvalid' })
    }
    setBusy(true)
    setMsg(null)
    try {
      await apiPatch('/auth/me', {
        bio_es: f.bio_es.trim() || null, bio_en: f.bio_en.trim() || null,
        ubicacion_es: f.ubicacion_es.trim() || null, ubicacion_en: f.ubicacion_en.trim() || null,
        instagram: f.instagram.trim() || null,
        redes_sociales: links,
      })
      await refreshProfile()
      refresh()
      setMsg({ ok: true, key: 'profile.saved' })
    } catch (err) {
      setMsg({ ok: false, key: errorKey(err) })
    } finally {
      setBusy(false)
    }
    return undefined
  }

  const onAvatar = async (e) => {
    const file = e.target.files?.[0]
    e.target.value = ''
    if (!file) return
    if (!OK_TYPES.includes(file.type)) return setMsg({ ok: false, key: 'upload.imageType' })
    if (file.size > 5 * 1024 * 1024) return setMsg({ ok: false, key: 'upload.imageSize' })
    setBusy(true)
    setMsg(null)
    try {
      const fd = new FormData()
      fd.append('imagen', file)
      await apiPostForm('/auth/me/avatar', fd)
      await refreshProfile()
      refresh()
      setMsg({ ok: true, key: 'profile.saved' })
    } catch (err) {
      setMsg({ ok: false, key: errorKey(err, 'image') })
    } finally {
      setBusy(false)
    }
    return undefined
  }

  return (
    <form onSubmit={save} className="hud mt-8 space-y-4 p-6">
      <T k="profile.editTitle" as="h2" className="title-rex block text-xl text-white" />
      <div className="flex items-center gap-4">
        <img src={mediaUrl(user.avatar_url) || initialsAvatar(user.nombre)} alt="" className="h-20 w-20 rounded-full border-2 border-nerv object-cover" />
        <label className="text-xs uppercase tracking-widest text-silver/70">
          <T k="profile.avatar" />
          <input type="file" accept="image/jpeg,image/png,image/webp" onChange={onAvatar} disabled={busy}
            className="mt-1 block text-sm normal-case tracking-normal file:mr-3 file:border file:border-nerv file:bg-transparent file:px-3 file:py-1 file:text-nerv" />
        </label>
      </div>
      <div className="grid gap-4 sm:grid-cols-2">
        <label className="block text-xs uppercase tracking-widest"><T k="profile.bioEs" />
          <textarea rows={3} maxLength={1500} value={f.bio_es} onChange={upd('bio_es')} className={inputCls} />
        </label>
        <label className="block text-xs uppercase tracking-widest"><T k="profile.bioEn" />
          <textarea rows={3} maxLength={1500} value={f.bio_en} onChange={upd('bio_en')} className={inputCls} />
        </label>
        <label className="block text-xs uppercase tracking-widest"><T k="profile.locEs" />
          <input maxLength={120} value={f.ubicacion_es} onChange={upd('ubicacion_es')} className={inputCls} />
        </label>
        <label className="block text-xs uppercase tracking-widest"><T k="profile.locEn" />
          <input maxLength={120} value={f.ubicacion_en} onChange={upd('ubicacion_en')} className={inputCls} />
        </label>
      </div>
      <label className="block text-xs uppercase tracking-widest"><T k="profile.instagram" />
        <input type="url" value={f.instagram} onChange={upd('instagram')} placeholder="https://instagram.com/…" className={inputCls} />
      </label>
      <fieldset>
        <legend className="text-xs uppercase tracking-widest"><T k="profile.socials" /></legend>
        {socials.map((r, i) => (
          <div key={i} className="mt-2 grid gap-2 sm:grid-cols-[160px_1fr]">
            <input aria-label={`${t('profile.socials')} ${i + 1}`} maxLength={40} placeholder="ArtStation" value={r.label} onChange={updSocial(i, 'label')} className={inputCls.replace('mt-1 ', '')} />
            <input type="url" aria-label="URL" placeholder="https://…" value={r.url} onChange={updSocial(i, 'url')} className={inputCls.replace('mt-1 ', '')} />
          </div>
        ))}
      </fieldset>
      {msg && (
        <p role={msg.ok ? 'status' : 'alert'} className={`border px-3 py-2 text-sm text-white ${msg.ok ? 'border-eva-green/60 bg-eva-green/10' : 'border-nerv/60 bg-nerv/10'}`}>
          <T k={msg.key} />
        </p>
      )}
      <button type="submit" disabled={busy} className="btn btn-solid disabled:opacity-50"><T k="profile.save" /></button>
    </form>
  )
}
