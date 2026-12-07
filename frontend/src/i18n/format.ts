import { useMemo } from 'react'
import { useTranslation } from 'react-i18next'

import { currentLanguage, type Language } from '.'

/** Dates and numbers in the format of the language (S9.2): "7 Dec 2026, 14:05" or "7. Dez. 2026, 14:05". */
const LOCALES: Record<Language, string> = { en: 'en-GB', de: 'de-AT' }

export type Formatters = {
  language: Language
  locale: string
  /** Date and time, e.g. for "checked at". */
  dateTime: (value: string | number | Date) => string
  /** Date and time with seconds, e.g. for log entries. */
  dateTimeLong: (value: string | number | Date) => string
  /** Date only. */
  date: (value: string | number | Date) => string
  /** Time only. */
  time: (value: string | number | Date) => string
  number: (value: number, options?: Intl.NumberFormatOptions) => string
}

const cache = new Map<Language, Formatters>()

export function formattersFor(language: Language = currentLanguage()): Formatters {
  const cached = cache.get(language)
  if (cached) return cached
  const locale = LOCALES[language]
  const dateTime = new Intl.DateTimeFormat(locale, { dateStyle: 'medium', timeStyle: 'short' })
  const dateTimeLong = new Intl.DateTimeFormat(locale, { dateStyle: 'medium', timeStyle: 'medium' })
  const date = new Intl.DateTimeFormat(locale, { dateStyle: 'medium' })
  const time = new Intl.DateTimeFormat(locale, { timeStyle: 'short' })
  const formatters: Formatters = {
    language,
    locale,
    dateTime: (value) => dateTime.format(new Date(value)),
    dateTimeLong: (value) => dateTimeLong.format(new Date(value)),
    date: (value) => date.format(new Date(value)),
    time: (value) => time.format(new Date(value)),
    number: (value, options) => new Intl.NumberFormat(locale, options).format(value),
  }
  cache.set(language, formatters)
  return formatters
}

/** The formatters of the current language; the component re-renders when the language changes. */
export function useFormat(): Formatters {
  const { i18n } = useTranslation()
  const language = currentLanguage(i18n.resolvedLanguage ?? i18n.language)
  return useMemo(() => formattersFor(language), [language])
}
