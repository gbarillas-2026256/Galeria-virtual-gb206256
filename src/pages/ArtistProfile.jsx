import { useState } from 'react'
import { useParams } from 'react-router-dom'
import { useGalleryData } from '../data/useGalleryData'
import { useI18n } from '../context/I18nContext'
import { useSeen } from '../context/SeenContext'
import { useOpenArtwork } from '../hooks/useOpenArtwork'
import LoadingPanel from '../components/LoadingPanel'
import StatusBadge from '../components/StatusBadge'
import T from '../components/T'
import TLink from '../components/TLink'
import ArtworkCard from '../components/ArtworkCard'
import ArtworkModal from '../components/ArtworkModal'

export default function ArtistProfile() {
  const { id } = useParams()
  const { artists, artworks, loading } = useGalleryData()
  const { L } = useI18n()
  const { seen } = useSeen()
  const openArtwork = useOpenArtwork()
  const [selected, setSelected] = useState(null)

  const artist = artists.find((a) => a.id === id) ?? artists[0]
  const works = artist ? artworks.filter((a) => a.artistId === artist.id) : []
  const open = (a) => { openArtwork(a); setSelected(a) }

  if (loading) return <section className="mx-auto max-w-6xl px-4 py-10"><LoadingPanel /></section>
  if (!artist) {
    return (
      <section className="mx-auto max-w-6xl px-4 py-10">
        <StatusBadge />
        <T k="artist.none" as="p" className="mt-16 text-center text-silver/70" />
      </section>
    )
  }

  return (
    <section className="mx-auto max-w-6xl px-4 py-10">
      <StatusBadge />
      <nav className="mb-6 flex flex-wrap items-center gap-2 text-xs uppercase tracking-widest" aria-label="Artistas">
        <T k="artist.select" className="text-silver/60" />
        {artists.map((a) => (
          <TLink
            key={a.id}
            to={`/artista/${a.id}`}
            className={`border px-3 py-1 ${a.id === artist.id ? 'border-nerv bg-nerv text-black' : 'border-nerv/40 hover:text-white'}`}
          >
            {a.name}
          </TLink>
        ))}
      </nav>

      <div className="hud grid gap-6 p-6 md:grid-cols-[200px_1fr]">
        <img
          src={artist.avatar}
          alt={artist.name}
          className="mx-auto h-44 w-44 rounded-full border-2 border-nerv object-cover shadow-[0_0_24px_rgba(239,64,54,.45)]"
        />
        <div>
          <h1 className="title-rex text-3xl text-white">{artist.name}</h1>
          <p className="mt-1 text-xs text-nerv">{L(artist.location)}</p>
          <T k="artist.bio" as="h2" className="mt-4 block text-xs uppercase tracking-widest text-nerv" />
          <p className="mt-1 text-silver">{L(artist.bio)}</p>
          <T k="artist.socials" as="h2" className="mt-4 block text-xs uppercase tracking-widest text-nerv" />
          <div className="mt-1 flex flex-wrap gap-4">
            {artist.socials.map((s) => (
              <a key={s.label} href={s.url} target="_blank" rel="noreferrer" className="underline hover:text-nerv">
                {s.label} ↗
              </a>
            ))}
          </div>
        </div>
      </div>

      <T k="artist.works" as="h2" className="title-rex mb-4 mt-10 block text-xl text-white" />
      <div className="grid grid-cols-2 gap-4 md:grid-cols-3 lg:grid-cols-4">
        {works.map((a) => <ArtworkCard key={a.id} artwork={a} seen={seen.has(a.id)} onOpen={open} />)}
      </div>

      {selected && <ArtworkModal artwork={selected} onClose={() => setSelected(null)} />}
    </section>
  )
}
