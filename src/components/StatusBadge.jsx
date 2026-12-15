import { API_ENABLED } from '../api/client'
import { useGalleryData } from '../data/useGalleryData'
import T from './T'

// "MODO DEMO" (datos de ejemplo) o "SIN CONEXIÓN" (últimos datos guardados)
export default function StatusBadge() {
  const { demo, stale, refresh } = useGalleryData()
  if (!demo && !stale) return null
  const kind = demo ? 'demo' : 'stale'
  const hint = demo && !API_ENABLED ? 'demo.hintNoApi' : `${kind}.hint`
  return (
    <div role="status" className="mb-4 flex flex-wrap items-center gap-3 border border-nerv/60 bg-nerv/10 px-3 py-2 text-xs">
      <T k={`${kind}.badge`} className="title-tech font-bold text-nerv" />
      <T k={hint} className="text-silver/80" />
      {API_ENABLED && (
        <button type="button" onClick={refresh} className="underline hover:text-nerv"><T k="common.retry" /></button>
      )}
    </div>
  )
}
