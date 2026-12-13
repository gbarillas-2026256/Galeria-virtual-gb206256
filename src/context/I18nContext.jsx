import { createContext, useCallback, useContext, useEffect, useMemo, useState } from 'react'
import { translations } from '../i18n/translations'

const Ctx = createContext(null)
export const useI18n = () => useContext(Ctx)

export function I18nProvider({ children }) {
  const [lang, setLang] = useState('es') // siempre arranca en español

  useEffect(() => {
    document.documentElement.lang = lang
    document.body.dataset.lang = lang
  }, [lang])

  const t = useCallback((k) => translations[lang][k] ?? translations.es[k] ?? k, [lang])
  // L: toma un objeto {es, en} y devuelve el idioma activo (texto plano se devuelve igual)
  const L = useCallback((o) => (o && typeof o === 'object' ? o[lang] ?? o.es : o), [lang])

  const value = useMemo(() => ({ lang, setLang, t, L }), [lang, t, L])
  return <Ctx.Provider value={value}>{children}</Ctx.Provider>
}
