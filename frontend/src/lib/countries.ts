import { currentLanguage } from '@/i18n'

/** The partner's country from the VAT prefix (S5.4). Same codes as VIES: EL is Greece, XI Northern Ireland. */

/** The EU VAT prefixes; most are ISO country codes. */
export const EU_VAT_PREFIXES = [
  'AT', 'BE', 'BG', 'CY', 'CZ', 'DE', 'DK', 'EE', 'EL', 'ES', 'FI', 'FR', 'HR', 'HU', 'IE', 'IT',
  'LT', 'LU', 'LV', 'MT', 'NL', 'PL', 'PT', 'RO', 'SE', 'SI', 'SK', 'XI',
] as const

/** VAT prefixes that are not ISO country codes. */
const ISO_CODE: Record<string, string> = { EL: 'GR' }
const NORTHERN_IRELAND = { en: 'Northern Ireland', de: 'Nordirland' } as const

/** The country's name in the language of the interface (S9.2), e.g. "Germany" or "Deutschland". */
export function countryName(prefix: string, language = currentLanguage()): string | null {
  const code = prefix.toUpperCase()
  if (!(EU_VAT_PREFIXES as readonly string[]).includes(code)) return null
  if (code === 'XI') return NORTHERN_IRELAND[language]
  const names = new Intl.DisplayNames([language === 'de' ? 'de-AT' : 'en-GB'], { type: 'region' })
  return names.of(ISO_CODE[code] ?? code) ?? null
}

/** "Germany (DE)" for "DE123456789"; null without a VAT number. */
export function vatCountry(vatNumber: string | null | undefined): string | null {
  if (!vatNumber || vatNumber.length < 2) return null
  const code = vatNumber.slice(0, 2).toUpperCase()
  const name = countryName(code)
  return name ? `${name} (${code})` : code
}

/** Partners from another EU country: only VIES and the BMF list apply, not the Austrian registers. */
export function isForeign(vatNumber: string | null | undefined): boolean {
  return Boolean(vatNumber) && vatNumber!.slice(0, 2).toUpperCase() !== 'AT'
}
