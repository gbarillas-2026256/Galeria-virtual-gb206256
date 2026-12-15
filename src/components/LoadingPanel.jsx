import { useEffect, useState } from 'react'
import T from './T'

// Pantalla de espera mientras el servidor responde (un servidor gratuito puede tardar ~1 minuto)
export default function LoadingPanel({ message = 'loading.connecting' }) {
  const [slow, setSlow] = useState(false)
  useEffect(() => {
    const id = setTimeout(() => setSlow(true), 8000)
    return () => clearTimeout(id)
  }, [])
  return (
    <div className="hud mx-auto my-16 max-w-xl p-8 text-center" role="status" aria-live="polite">
      <T k={message} as="p" className="title-tech animate-blink text-sm text-white" />
      <div className="mx-auto mt-4 h-1 w-48 animate-pulse bg-nerv/70" />
      {slow && <T k="loading.slow" as="p" className="mt-4 text-xs text-silver/70" />}
    </div>
  )
}
