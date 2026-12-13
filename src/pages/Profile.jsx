import { useGalleryData } from '../data/useGalleryData'
import { useI18n } from '../context/I18nContext'
import { useSeen } from '../context/SeenContext'
import T from '../components/T'

export default function Profile() {
  const { artworks } = useGalleryData()
  const { L } = useI18n()
  const { seen, resetSeen } = useSeen()
  const seenWorks = artworks.filter((a) => seen.has(a.id))
  const pct = Math.round((seenWorks.length / artworks.length) * 100)

  return (
    <section className="mx-auto max-w-4xl px-4 py-10">
      <T k="profile.title" as="h1" className="title-rex block text-3xl text-white md:text-4xl" />

      <div className="hud mt-6 space-y-4 p-6">
        <p className="text-xs uppercase tracking-widest text-nerv">
          <T k="profile.callsign" />: <span className="text-white">PILOTO-0001</span>
        </p>
        <div>
          <div className="mb-2 flex justify-between text-xs uppercase tracking-widest">
            <T k="profile.progress" /><span className="text-nerv">{pct}%</span>
          </div>
          <div className="h-3 border border-nerv/40 bg-black p-[2px]">
            <div className="h-full bg-nerv" style={{ width: `${pct}%` }} />
          </div>
        </div>
        <div className="flex flex-wrap gap-3">
          <button type="button" disabled className="btn cursor-not-allowed opacity-40"><T k="profile.login" /></button>
          <button type="button" disabled className="btn cursor-not-allowed opacity-40"><T k="profile.register" /></button>
          <button type="button" disabled className="btn cursor-not-allowed opacity-40"><T k="profile.upload" /></button>
        </div>
        <T k="profile.phase" as="p" className="text-xs text-silver/60" />
      </div>

      <T k="profile.seen" as="h2" className="title-rex mb-3 mt-10 block text-xl text-white" />
      {seenWorks.length === 0 ? (
        <T k="profile.none" as="p" className="text-silver/70" />
      ) : (
        <div className="grid grid-cols-3 gap-3 sm:grid-cols-4 md:grid-cols-6">
          {seenWorks.map((a) => (
            <img key={a.id} src={a.image} alt={L(a.title)} title={L(a.title)} className="aspect-[4/5] w-full border border-nerv/40 object-cover" />
          ))}
        </div>
      )}
      <button type="button" onClick={resetSeen} className="mt-6 text-xs underline hover:text-nerv">
        <T k="profile.reset" />
      </button>
    </section>
  )
}
