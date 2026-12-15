import { useEffect, useState } from 'react'
import { useAuth } from '../context/AuthContext'
import { useI18n } from '../context/I18nContext'
import { mediaUrl } from '../data/adapters'
import { useGalleryData } from '../data/useGalleryData'
import T from './T'
import TypeBadge from './TypeBadge'

const MAX_BYTES = 5 * 1024 * 1024
const OK_TYPES = ['image/jpeg', 'image/png', 'image/webp']
const TEXT_FIELDS = [
  'titulo_es', 'titulo_en', 'tecnica_es', 'tecnica_en', 'origen_es', 'origen_en',
  'creditos_es', 'creditos_en', 'descripcion_es', 'descripcion_en', 'medidas', 'instagram_url',
]
const EN_FOLLOWS_ES = ['titulo_en', 'tecnica_en'] // si se dejan vacíos, el backend copia el español
const inputCls = 'w-full border border-nerv/40 bg-carbon px-3 py-2 text-white focus:border-nerv focus:outline-none'

const splitRefs = (s) => s.split(',').map((x) => x.trim()).filter(Boolean)

function initialValues(a) {
  const blank = { ...Object.fromEntries(TEXT_FIELDS.map((f) => [f, ''])), referencias: '', ano: '', tipo: '' }
  if (!a) return blank
  const v = {
    titulo_es: a.titulo.es ?? '', titulo_en: a.titulo.en ?? '',
    tecnica_es: a.tecnica.es ?? '', tecnica_en: a.tecnica.en ?? '',
    origen_es: a.origen.es ?? '', origen_en: a.origen.en ?? '',
    creditos_es: a.creditos.es ?? '', creditos_en: a.creditos.en ?? '',
    descripcion_es: a.descripcion.es ?? '', descripcion_en: a.descripcion.en ?? '',
    medidas: a.medidas ?? '', instagram_url: a.instagram_url ?? '',
    referencias: (a.referencias ?? []).join(', '), ano: a.ano ? String(a.ano) : '', tipo: a.tipo,
  }
  // El backend copia ES→EN cuando falta el inglés: se muestra vacío para que siga al español.
  if (v.titulo_en === v.titulo_es) v.titulo_en = ''
  if (v.tecnica_en === v.tecnica_es) v.tecnica_en = ''
  return v
}

function Field({ label, children }) {
  return (
    <label className="block text-xs uppercase tracking-widest text-silver/70">
      <T k={label} />
      <div className="mt-1 normal-case tracking-normal">{children}</div>
    </label>
  )
}

// mode="create" (POST) o "edit" (PUT: solo envía lo que cambió y usa `limpiar` para vaciar campos)
export default function ArtworkForm({ mode = 'create', initial = null, busy = false, error = null, onSubmit }) {
  const { user } = useAuth()
  const { t, L } = useI18n()
  const { types } = useGalleryData()
  const [base] = useState(() => initialValues(initial))
  const [v, setV] = useState(base)
  const [file, setFile] = useState(null)
  const [preview, setPreview] = useState(null)
  const [localError, setLocalError] = useState(null)

  useEffect(() => {
    if (!file) { setPreview(null); return undefined }
    const url = URL.createObjectURL(file)
    setPreview(url)
    return () => URL.revokeObjectURL(url)
  }, [file])

  const set = (k) => (e) => setV((p) => ({ ...p, [k]: e.target.value }))
  const text = (k, extra = {}) => <input className={inputCls} value={v[k]} onChange={set(k)} {...extra} />

  const onFile = (e) => {
    const f = e.target.files?.[0]
    setLocalError(null)
    if (!f) return setFile(null)
    if (!OK_TYPES.includes(f.type)) { e.target.value = ''; setFile(null); return setLocalError('upload.imageType') }
    if (f.size > MAX_BYTES) { e.target.value = ''; setFile(null); return setLocalError('upload.imageSize') }
    return setFile(f)
  }

  const submit = async (e) => {
    e.preventDefault()
    setLocalError(null)
    const c = Object.fromEntries(Object.entries(v).map(([k, x]) => [k, x.trim()]))
    if (!c.titulo_es || !c.tecnica_es || !c.tipo) return setLocalError('upload.requiredFields')
    if (c.ano && !(Number(c.ano) >= 1900 && Number(c.ano) <= 2100)) return setLocalError('upload.yearInvalid')
    if (c.instagram_url && !/^https?:\/\//i.test(c.instagram_url)) return setLocalError('upload.urlInvalid')
    if (mode === 'create' && !file) return setLocalError('upload.imageRequired')

    const fd = new FormData()
    const limpiar = []
    const refs = splitRefs(c.referencias)
    if (mode === 'create') {
      for (const [k, val] of Object.entries(c)) if (k !== 'referencias' && val !== '') fd.append(k, val)
      if (refs.length) fd.append('referencias', JSON.stringify(refs))
    } else {
      for (const [k, val] of Object.entries(c)) {
        if (k === 'referencias') continue
        if (val === base[k]) {
          if (val === '' && EN_FOLLOWS_ES.includes(k)) limpiar.push(k) // que el inglés siga al español actual
          continue
        }
        if (val === '') limpiar.push(k) // un campo vacío no llega al servidor: se pide limpiarlo
        else fd.append(k, val)
      }
      if (JSON.stringify(refs) !== JSON.stringify(splitRefs(base.referencias))) {
        if (refs.length) fd.append('referencias', JSON.stringify(refs))
        else limpiar.push('referencias')
      }
      if (limpiar.length) fd.append('limpiar', limpiar.join(','))
    }
    if (file) fd.append('imagen', file)
    return onSubmit(fd)
  }

  const shownImage = preview || (initial ? mediaUrl(initial.imagen_url) : null)
  const errKey = localError || error
  const title = v.titulo_es.trim()

  return (
    <form onSubmit={submit} className="grid gap-6 lg:grid-cols-[1fr_280px]" noValidate>
      <div className="hud space-y-4 p-5">
        <div className="grid gap-4 sm:grid-cols-2">
          <Field label="upload.titleEs">{text('titulo_es', { maxLength: 200, required: true })}</Field>
          <Field label="upload.titleEn">{text('titulo_en', { maxLength: 200 })}</Field>
          <Field label="upload.techEs">{text('tecnica_es', { maxLength: 120, required: true })}</Field>
          <Field label="upload.techEn">{text('tecnica_en', { maxLength: 120 })}</Field>
          <Field label="upload.originEs">{text('origen_es', { maxLength: 200 })}</Field>
          <Field label="upload.originEn">{text('origen_en', { maxLength: 200 })}</Field>
          <Field label="upload.creditsEs">{text('creditos_es', { maxLength: 300 })}</Field>
          <Field label="upload.creditsEn">{text('creditos_en', { maxLength: 300 })}</Field>
          <Field label="upload.descEs">
            <textarea className={inputCls} rows={3} maxLength={3000} value={v.descripcion_es} onChange={set('descripcion_es')} />
          </Field>
          <Field label="upload.descEn">
            <textarea className={inputCls} rows={3} maxLength={3000} value={v.descripcion_en} onChange={set('descripcion_en')} />
          </Field>
        </div>
        <T k="upload.enHint" as="p" className="text-xs text-silver/60" />

        <div className="grid gap-4 sm:grid-cols-3">
          <Field label="upload.year">{text('ano', { type: 'number', min: 1900, max: 2100, inputMode: 'numeric' })}</Field>
          <Field label="upload.size">{text('medidas', { maxLength: 80, placeholder: '60 × 80 cm' })}</Field>
          <Field label="upload.instagram">{text('instagram_url', { type: 'url', placeholder: 'https://instagram.com/p/…' })}</Field>
        </div>
        <Field label="upload.references">{text('referencias', { placeholder: 'Neon Genesis Evangelion, Gótico' })}</Field>

        <fieldset>
          <legend className="text-xs uppercase tracking-widest text-silver/70"><T k="upload.type" /></legend>
          <div role="radiogroup" className="mt-2 flex flex-wrap gap-2">
            {Object.entries(types).map(([key, { color }]) => {
              const on = v.tipo === key
              return (
                <button
                  key={key} type="button" role="radio" aria-checked={on}
                  onClick={() => setV((p) => ({ ...p, tipo: key }))}
                  className="rounded-sm border px-3 py-1 text-xs uppercase tracking-wider transition"
                  style={{ color: on ? '#0B0B0D' : color, borderColor: color, background: on ? color : `${color}15` }}
                >
                  {t(`types.${key}`)}
                </button>
              )
            })}
          </div>
        </fieldset>

        <Field label={mode === 'edit' ? 'upload.imageEdit' : 'upload.image'}>
          <input type="file" accept="image/jpeg,image/png,image/webp" onChange={onFile} className="w-full text-sm file:mr-3 file:border file:border-nerv file:bg-transparent file:px-3 file:py-1 file:text-nerv" />
        </Field>
        <T k="upload.imageHint" as="p" className="text-xs text-silver/60" />
        {mode === 'edit' && <T k="upload.editNote" as="p" className="text-xs text-silver/60" />}
        {mode === 'create' && user?.rol !== 'admin' && <T k="upload.pendingNote" as="p" className="text-xs text-nerv" />}

        {errKey && <p role="alert" className="border border-nerv/60 bg-nerv/10 px-3 py-2 text-sm text-white"><T k={errKey} /></p>}
        <button type="submit" disabled={busy} className="btn btn-solid disabled:opacity-50">
          <T k={busy ? 'upload.sending' : mode === 'edit' ? 'upload.save' : 'upload.submit'} />
        </button>
      </div>

      <aside className="lg:sticky lg:top-20 lg:self-start">
        <T k="upload.preview" as="p" className="mb-2 text-xs uppercase tracking-widest text-nerv" />
        <div className="hud">
          <div className="aspect-[4/5] overflow-hidden bg-black">
            {shownImage ? <img src={shownImage} alt="" className="h-full w-full object-cover" /> : (
              <div className="flex h-full items-center justify-center text-4xl text-nerv/40">◇</div>
            )}
          </div>
          <div className="space-y-2 p-3">
            <p className="title-tech text-xs text-white">{title || '…'}</p>
            <p className="text-xs text-silver/70">{user?.nombre}</p>
            {v.tipo && <TypeBadge type={v.tipo} />}
          </div>
        </div>
      </aside>
    </form>
  )
}
