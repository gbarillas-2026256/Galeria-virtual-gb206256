import { useI18n } from '../context/I18nContext'

export default function LanguageToggle() {
  const { lang, setLang } = useI18n()
  return (
    <div role="group" aria-label="Idioma / Language" className="flex border border-nerv/50 text-xs">
      {['es', 'en'].map((l) => (
        <button
          key={l}
          type="button"
          data-lang-btn={l}
          aria-pressed={lang === l}
          onClick={() => setLang(l)}
          className={`px-3 py-1 uppercase tracking-widest transition ${
            lang === l ? 'bg-nerv text-black' : 'text-silver hover:text-white'
          }`}
        >
          {l}
        </button>
      ))}
    </div>
  )
}
