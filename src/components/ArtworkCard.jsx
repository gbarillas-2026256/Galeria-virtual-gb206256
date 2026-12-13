import { useI18n } from '../context/I18nContext'
import { useGalleryData } from '../data/useGalleryData'
import TypeBadge from './TypeBadge'

export default function ArtworkCard({ artwork: a, seen, onOpen }) {
  const { L } = useI18n()
  const { artistById } = useGalleryData()
  return (
    <button
      type="button"
      onClick={() => onOpen(a)}
      className="hud group text-left transition hover:-translate-y-1 hover:border-nerv focus:outline-none focus-visible:ring-2 focus-visible:ring-nerv"
    >
      <div className="relative aspect-[4/5] overflow-hidden bg-black">
        <img
          src={a.image}
          alt={L(a.title)}
          loading="lazy"
          className={`h-full w-full object-cover transition duration-500 group-hover:scale-105 ${
            seen ? '' : 'brightness-75 grayscale'
          }`}
        />
        <span className="absolute left-2 top-2 bg-black/70 px-2 py-0.5 text-xs text-nerv">
          #{String(a.no).padStart(3, '0')}
        </span>
        {seen && (
          <span className="absolute right-2 top-2 h-3 w-3 rounded-full bg-eva-green shadow-[0_0_8px_#9EF01A]" />
        )}
      </div>
      <div className="space-y-2 p-3">
        <h3 className="title-tech text-xs text-white">{L(a.title)}</h3>
        <p className="text-xs text-silver/70">{artistById[a.artistId].name}</p>
        <TypeBadge type={a.type} />
      </div>
    </button>
  )
}
