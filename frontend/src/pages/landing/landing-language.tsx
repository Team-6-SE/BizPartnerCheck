import { useTranslation } from 'react-i18next'

import { currentLanguage, LANGUAGES, setLanguage } from '@/i18n'

/** EN / DE in the top corner of the landing page (S9.2); the choice is remembered. */
export function LandingLanguage() {
  const { t, i18n } = useTranslation()
  const language = currentLanguage(i18n.resolvedLanguage)
  return (
    <nav className="lp-topbar" aria-label={t('landing.language')}>
      {LANGUAGES.map((value) => (
        <button
          key={value}
          type="button"
          lang={value}
          className="lp-link-button"
          aria-pressed={value === language}
          style={value === language ? { fontWeight: 700 } : undefined}
          onClick={() => void setLanguage(value)}
        >
          <span aria-hidden="true">{value.toUpperCase()}</span>
          <span className="sr-only">{t(`common.languages.${value}`)}</span>
        </button>
      ))}
    </nav>
  )
}
