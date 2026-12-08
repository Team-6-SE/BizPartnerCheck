/**
 * German and English interface (S9.2). All texts live in ./en.ts and ./de.ts.
 *
 * Language: the choice remembered in this browser, otherwise the browser's language, otherwise
 * English. The same storage key is used for Keycloak's sign-in pages (`ui_locales`), so the app,
 * the registration and the sign-in always speak the same language.
 */
import i18n from 'i18next'
import LanguageDetector from 'i18next-browser-languagedetector'
import { initReactI18next } from 'react-i18next'

import { de } from './de'
import { en } from './en'

export type Language = 'en' | 'de'

export const LANGUAGES: readonly Language[] = ['en', 'de']

/** Kept from before i18n, so a language chosen earlier is still remembered. */
export const LANGUAGE_STORAGE_KEY = 'bizpartnercheck.language'

export const resources = {
  en: { translation: en },
  de: { translation: de },
} as const

function applyToDocument(language: string): void {
  if (typeof document !== 'undefined') document.documentElement.lang = language
}

void i18n
  .use(LanguageDetector)
  .use(initReactI18next)
  .init({
    resources,
    // The texts are bundled: ready at once, also in unit tests.
    initAsync: false,
    fallbackLng: 'en',
    supportedLngs: LANGUAGES,
    // "de-AT" and "de-DE" both use the German texts.
    nonExplicitSupportedLngs: true,
    load: 'languageOnly',
    detection: {
      order: ['localStorage', 'navigator'],
      lookupLocalStorage: LANGUAGE_STORAGE_KEY,
      caches: ['localStorage'],
    },
    interpolation: {
      // React escapes the output already.
      escapeValue: false,
    },
  })

applyToDocument(currentLanguage())
i18n.on('languageChanged', (language) => applyToDocument(currentLanguage(language)))

/** The language in use, always "en" or "de". */
export function currentLanguage(language: string = i18n.resolvedLanguage ?? i18n.language ?? 'en'): Language {
  return language.toLowerCase().startsWith('de') ? 'de' : 'en'
}

/** Switches the language everywhere and remembers it in this browser. */
export function setLanguage(language: Language): Promise<unknown> {
  return i18n.changeLanguage(language)
}

export default i18n
