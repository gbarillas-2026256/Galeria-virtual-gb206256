import { useState } from 'react'
import { apiPostForm, errorKey } from '../api/client'
import ArtworkForm from '../components/ArtworkForm'
import T from '../components/T'
import TLink from '../components/TLink'
import { useAuth } from '../context/AuthContext'
import { useGalleryData } from '../data/useGalleryData'

export default function Upload() {
  const { refreshProfile } = useAuth()
  const { refresh } = useGalleryData()
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState(null)
  const [done, setDone] = useState(null) // obra recién creada
  const [formKey, setFormKey] = useState(0) // cambiar la key reinicia el formulario

  const submit = async (fd) => {
    setBusy(true)
    setError(null)
    try {
      const obra = await apiPostForm('/artworks', fd)
      setDone(obra)
      refreshProfile().catch(() => {}) // al subir la primera obra el rol pasa a "artista"
      if (obra.estado === 'aprobada') refresh() // las obras del admin se publican directo
    } catch (err) {
      setError(errorKey(err, 'image'))
    } finally {
      setBusy(false)
    }
  }

  return (
    <section className="mx-auto max-w-6xl px-4 py-10">
      <T k="upload.title" as="h1" className="title-rex block text-3xl text-white md:text-4xl" />
      {done && (
        <div role="status" className="hud mt-6 flex flex-wrap items-center gap-4 p-4">
          <T k={done.estado === 'aprobada' ? 'upload.successPublished' : 'upload.successPending'} className="text-white" />
          <TLink to="/mis-obras" className="btn text-xs"><T k="upload.goMine" /></TLink>
          <button type="button" className="underline hover:text-nerv" onClick={() => { setDone(null); setFormKey((k) => k + 1) }}>
            <T k="upload.another" />
          </button>
        </div>
      )}
      {!done && (
        <div className="mt-6">
          <ArtworkForm key={formKey} mode="create" busy={busy} error={error} onSubmit={submit} />
        </div>
      )}
    </section>
  )
}
