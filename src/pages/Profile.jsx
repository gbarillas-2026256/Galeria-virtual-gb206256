import { API_ENABLED } from '../api/client'
import LoadingPanel from '../components/LoadingPanel'
import ProfileEditor from '../components/ProfileEditor'
import T from '../components/T'
import TLink from '../components/TLink'
import { useAuth } from '../context/AuthContext'
import { useI18n } from '../context/I18nContext'
import { useSeen } from '../context/SeenContext'
import { useGalleryData } from '../data/useGalleryData'

export default function Profile() {
  const { artworks } = useGalleryData()
  const { L, t } = useI18n()
  const { seen, resetSeen } = useSeen()
  const { user, isAuthenticated, isAdmin, loading } = useAuth()
  const seenWorks = artworks.filter((a) => seen.has(a.id))
  const pct = artworks.length ? Math.round((seenWorks.length / artworks.length) * 100) : 0

  if (loading) return <section className="mx-auto max-w-4xl px-4 py-10"><LoadingPanel /></section>

  return (
    <section className="mx-auto max-w-4xl px-4 py-10">
      <T k="profile.title" as="h1" className="title-rex block text-3xl text-white md:text-4xl" />

      <div className="hud mt-6 space-y-4 p-6">
        {isAuthenticated ? (
          <>
            <p className="title-tech text-lg text-white">{user.nombre}</p>
            <p className="text-xs uppercase tracking-widest text-nerv">
              <T k="profile.email" />: <span className="normal-case text-silver">{user.email}</span>
              {' · '}<T k="profile.role" />: <span className="text-silver">{t(`role.${user.rol}`)}</span>
            </p>
            <div className="flex flex-wrap gap-3">
              <TLink to="/subir" className="btn btn-solid"><T k="nav.upload" /></TLink>
              <TLink to="/mis-obras" className="btn"><T k="nav.mine" /></TLink>
              {isAdmin && <TLink to="/admin" className="btn"><T k="nav.admin" /></TLink>}
              {user.rol !== 'usuario' && <TLink to={`/artista/${user.slug}`} className="btn"><T k="profile.viewPublic" /></TLink>}
            </div>
          </>
        ) : (
          <>
            <p className="text-xs uppercase tracking-widest text-nerv">
              <T k="profile.callsign" />: <span className="text-white">PILOTO-0001</span>
            </p>
            {API_ENABLED && (
              <>
                <T k="profile.loginPrompt" as="p" className="text-silver/80" />
                <div className="flex flex-wrap gap-3">
                  <TLink to="/login" className="btn btn-solid"><T k="profile.login" /></TLink>
                  <TLink to="/register" className="btn"><T k="profile.register" /></TLink>
                </div>
              </>
            )}
          </>
        )}
        <div>
          <div className="mb-2 flex justify-between text-xs uppercase tracking-widest">
            <T k="profile.progress" /><span className="text-nerv">{pct}%</span>
          </div>
          <div className="h-3 border border-nerv/40 bg-black p-[2px]">
            <div className="h-full bg-nerv" style={{ width: `${pct}%` }} />
          </div>
        </div>
      </div>

      {isAuthenticated && <ProfileEditor />}

      <T k="profile.seen" as="h2" className="title-rex mb-3 mt-10 block text-xl text-white" />
      {seenWorks.length === 0 ? (
        <T k="profile.none" as="p" className="text-silver/70" />
      ) : (
        <div className="grid grid-cols-3 gap-3 sm:grid-cols-4 md:grid-cols-6">
          {seenWorks.map((a) => (
            <img key={a.id} src={a.thumb || a.image} alt={L(a.title)} title={L(a.title)} className="aspect-[4/5] w-full border border-nerv/40 object-cover" />
          ))}
        </div>
      )}
      <button type="button" onClick={resetSeen} className="mt-6 text-xs underline hover:text-nerv">
        <T k="profile.reset" />
      </button>
    </section>
  )
}
