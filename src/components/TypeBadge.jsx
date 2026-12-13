import { useI18n } from '../context/I18nContext'
import { useGalleryData } from '../data/useGalleryData'

export default function TypeBadge({ type }) {
  const { t } = useI18n()
  const { types } = useGalleryData()
  const c = types[type].color
  return (
    <span
      data-i18n={`types.${type}`}
      className="inline-block rounded-sm border px-2 py-0.5 text-[11px] uppercase tracking-wider"
      style={{ color: c, borderColor: c, background: `${c}22` }}
    >
      {t(`types.${type}`)}
    </span>
  )
}
