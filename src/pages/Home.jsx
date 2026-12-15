import { useGalleryData } from '../data/useGalleryData'
import { useSeen } from '../context/SeenContext'
import { useI18n } from '../context/I18nContext'
import T from '../components/T'
import TLink from '../components/TLink'

function Radar() {
  return (
    <div className="relative mx-auto h-56 w-56 md:h-72 md:w-72" aria-hidden="true">
      <div className="absolute inset-0 rounded-full border border-nerv/60" />
      <div className="absolute inset-[16%] rounded-full border border-nerv/40" />
      <div className="absolute inset-[33%] rounded-full border border-nerv/30" />
      <div className="absolute left-1/2 top-0 h-full w-px bg-nerv/30" />
      <div className="absolute left-0 top-1/2 h-px w-full bg-nerv/30" />
      <div
        className="absolute inset-0 animate-[spin_4s_linear_infinite] rounded-full"
        style={{ background: 'conic-gradient(from 0deg, rgba(239,64,54,.55), transparent 25%)' }}
      />
      <span className="absolute left-[62%] top-[30%] h-2 w-2 animate-blink rounded-full bg-eva-green" />
      <span className="absolute left-[35%] top-[65%] h-2 w-2 animate-blink rounded-full bg-nerv" />
    </div>
  )
}

export default function Home() {
  const { artworks, artists, types } = useGalleryData()
  const { seen } = useSeen()
  const { L } = useI18n()
  const count = artworks.filter((a) => seen.has(a.id)).length
  const pct = artworks.length ? Math.round((count / artworks.length) * 100) : 0
  const stats = [
    ['home.works', artworks.length],
    ['home.artists', artists.length],
    ['home.types', Object.keys(types).length],
  ]

  return (
    <section className="mx-auto max-w-6xl px-4 py-12 md:py-20">
      <div className="grid items-center gap-10 md:grid-cols-[1.3fr_1fr]">
        <div>
          <T k="home.kicker" as="p" className="mb-3 text-xs tracking-[0.3em] text-nerv" />
          <h1 className="title-rex text-4xl leading-tight text-white md:text-6xl"><T k="home.title" /></h1>
          <T k="home.subtitle" as="p" className="mt-5 max-w-xl text-silver/80" />
          <div className="mt-8 flex flex-wrap gap-3">
            <TLink to="/galeria" className="btn btn-solid"><T k="home.cta" /></TLink>
            <TLink to="/artista" className="btn"><T k="home.cta2" /></TLink>
          </div>
        </div>
        <Radar />
      </div>

      <div className="mt-14 grid gap-4 sm:grid-cols-3">
        {stats.map(([k, n]) => (
          <div key={k} className="hud p-4 text-center">
            <p className="title-rex text-3xl text-white">{String(n).padStart(2, '0')}</p>
            <T k={k} as="p" className="text-xs uppercase tracking-widest text-nerv" />
          </div>
        ))}
      </div>

      <div className="hud mt-4 p-4">
        <div className="mb-2 flex justify-between text-xs uppercase tracking-widest">
          <T k="home.sync" /><span className="text-nerv">{pct}%</span>
        </div>
        <div className="h-2 bg-black"><div className="h-full bg-nerv transition-all" style={{ width: `${pct}%` }} /></div>
      </div>

      {artworks.length > 0 && <T k="home.featured" as="h2" className="title-rex mb-4 mt-14 block text-xl text-white" />}
      <div className="grid gap-4 sm:grid-cols-3">
        {[...artworks].sort((a, b) => Number(b.featured ?? 0) - Number(a.featured ?? 0)).slice(0, 3).map((a) => (
          <TLink key={a.id} to="/galeria" className="hud block transition hover:-translate-y-1 hover:border-nerv">
            <img src={a.thumb || a.image} alt={L(a.title)} loading="lazy" className="aspect-[4/5] w-full object-cover" />
            <p className="title-tech p-3 text-xs text-white">{L(a.title)}</p>
          </TLink>
        ))}
      </div>
    </section>
  )
}
