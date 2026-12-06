/** The partner's country from the VAT prefix (S5.4). Same codes as VIES: EL is Greece, XI Northern Ireland. */

export const EU_COUNTRIES: Record<string, string> = {
  AT: 'Austria',
  BE: 'Belgium',
  BG: 'Bulgaria',
  CY: 'Cyprus',
  CZ: 'Czechia',
  DE: 'Germany',
  DK: 'Denmark',
  EE: 'Estonia',
  EL: 'Greece',
  ES: 'Spain',
  FI: 'Finland',
  FR: 'France',
  HR: 'Croatia',
  HU: 'Hungary',
  IE: 'Ireland',
  IT: 'Italy',
  LT: 'Lithuania',
  LU: 'Luxembourg',
  LV: 'Latvia',
  MT: 'Malta',
  NL: 'Netherlands',
  PL: 'Poland',
  PT: 'Portugal',
  RO: 'Romania',
  SE: 'Sweden',
  SI: 'Slovenia',
  SK: 'Slovakia',
  XI: 'Northern Ireland',
}

/** "Germany (DE)" for "DE123456789"; null without a VAT number. */
export function vatCountry(vatNumber: string | null | undefined): string | null {
  if (!vatNumber || vatNumber.length < 2) return null
  const code = vatNumber.slice(0, 2).toUpperCase()
  const name = EU_COUNTRIES[code]
  return name ? `${name} (${code})` : code
}

/** Partners from another EU country: only VIES and the BMF list apply, not the Austrian registers. */
export function isForeign(vatNumber: string | null | undefined): boolean {
  return Boolean(vatNumber) && vatNumber!.slice(0, 2).toUpperCase() !== 'AT'
}
