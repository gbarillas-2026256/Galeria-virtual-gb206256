import { useI18n } from '../context/I18nContext'

// Texto traducible con el patrón data-i18n
export default function T({ k, as: Tag = 'span', ...rest }) {
  const { t } = useI18n()
  return <Tag data-i18n={k} {...rest}>{t(k)}</Tag>
}
