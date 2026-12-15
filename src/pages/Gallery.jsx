import { useMemo, useState } from 'react'
import { useGalleryData } from '../data/useGalleryData'
import { useI18n } from '../context/I18nContext'
import { useSeen } from '../context/SeenContext'
import { useOpenArtwork } from '../hooks/useOpenArtwork'
import LoadingPanel from '../components/LoadingPanel'
import StatusBadge from '../components/StatusBadge'
import T from '../components/T'
import ArtworkCard from '../components/ArtworkCard'
import ArtworkModal from '../components/ArtworkModal'

const norm = (s) => s.toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g, '')
const empty = { artist: '', type: '', technique: '', year: '' }

function Sel({ k, value, onChange, children }) {
  const { t } = useI18n()
  return (
    <label className="flex flex-col gap-1 text-[11px] uppercase tracking-widest text-silver/70">
      <T k={k} />
      <select
        value={value}
        onChange={(e) => onChange(e.target.value)}
        className="border border-nerv/40 bg-carbon px-2 py-2 text-sm normal-case tracking-normal text-white focus:border-nerv focus:outline-none"
      >
        <option value="">{t('gallery.all')}</option>
        {children}
      </select>
    </label>
  )
}

export default function Gallery() {
  const { artworks, artists, types, artistById, loading } = useGalleryData()
  const { t, L, lang } = useI18n()
  const { seen } = useSeen()
  const openArtwork = useOpenArtwork()
  const [q, setQ] = useState('')
  const [f, setF] = useState(empty)
  const [selected, setSelected] = useState(null)

  const techniques = useMemo(() => [...new Set(artworks.map((a) => L(a.technique)))], [artworks, L])
  const years = useMemo(() => [...new Set(artworks.map((a) => a.year))].sort((x, y) => y - x), [artworks])

  const filtered = useMemo(() => {
    const nq = norm(q.trim())
    return artworks.filter((a) => {
      if (f.artist && a.artistId !== f.artist) return false
      if (f.type && a.type !== f.type) return false
      if (f.technique && L(a.technique) !== f.technique) return false
      if (f.year && String(a.year) !== f.year) return false
      if (!nq) return true
      const hay = norm([a.title.es, a.title.en, artistById[a.artistId].name, ...a.references].join(' '))
      return hay.includes(nq)
    })
  }, [artworks, artistById, q, f, L, lang])

  const seenCount = artworks.filter((a) => seen.has(a.id)).length
  const pct = artworks.length ? Math.round((seenCount / artworks.length) * 100) : 0
  const set = (key) => (v) => setF((p) => ({ ...p, [key]: v }))
  const open = (a) => { openArtwork(a); setSelected(a) }

  if (loading) return <section className="mx-auto max-w-6xl px-4 py-10"><LoadingPanel /></section>

  return (
    <section className="mx-auto max-w-6xl px-4 py-10">
      <T k="gallery.title" as="h1" className="title-rex block text-3xl text-white md:text-4xl" />
      <div className="mt-4"><StatusBadge /></div>
      {artworks.length === 0 && <T k="gallery.noWorks" as="p" className="mt-16 text-center text-silver/70" />}

      {artworks.length > 0 && (<>
      <div className="hud mt-6 p-4">
        <div className="mb-2 flex justify-between text-xs uppercase tracking-widest">
          <T k="gallery.progress" />
          <span className="text-nerv">{seenCount} / {artworks.length}</span>
        </div>
        <div className="h-3 border border-nerv/40 bg-black p-[2px]">
          <div className="h-full bg-nerv transition-all duration-500" style={{ width: `${pct}%` }} />
        </div>
      </div>

      <div className="mt-6 space-y-4">
        <input
          type="search"
          value={q}
          onChange={(e) => setQ(e.target.value)}
          placeholder={t('gallery.search')}
          data-i18n-placeholder="gallery.search"
          aria-label={t('gallery.search')}
          className="w-full border border-nerv/50 bg-carbon px-4 py-3 text-white placeholder:text-silver/40 focus:border-nerv focus:outline-none"
        />
        <div className="grid grid-cols-2 gap-3 md:grid-cols-4">
          <Sel k="gallery.artist" value={f.artist} onChange={set('artist')}>
            {artists.map((a) => <option key={a.id} value={a.id}>{a.name}</option>)}
          </Sel>
          <Sel k="gallery.type" value={f.type} onChange={set('type')}>
            {Object.keys(types).map((k) => <option key={k} value={k}>{t(`types.${k}`)}</option>)}
          </Sel>
          <Sel k="gallery.technique" value={f.technique} onChange={set('technique')}>
            {techniques.map((x) => <option key={x} value={x}>{x}</option>)}
          </Sel>
          <Sel k="gallery.year" value={f.year} onChange={set('year')}>
            {years.map((y) => <option key={y} value={y}>{y}</option>)}
          </Sel>
        </div>
        <div className="flex items-center justify-between text-xs text-silver/70">
          <span>{filtered.length} <T k="gallery.results" /></span>
          <button type="button" className="underline hover:text-nerv" onClick={() => { setQ(''); setF(empty) }}>
            <T k="gallery.reset" />
          </button>
        </div>
      </div>

      {filtered.length === 0 ? (
        <T k="gallery.empty" as="p" className="mt-16 text-center text-nerv" />
      ) : (
        <div className="mt-6 grid grid-cols-2 gap-4 md:grid-cols-3 lg:grid-cols-4">
          {filtered.map((a) => (
            <ArtworkCard key={a.id} artwork={a} seen={seen.has(a.id)} onOpen={open} />
          ))}
        </div>
      )}

      </>)}

      {selected && <ArtworkModal artwork={selected} onClose={() => setSelected(null)} />}
    </section>
  )
}
