import type { Formatters } from '@/i18n/format'

/** "2025-12-31" as a local date, so no time zone moves it to the day before. */
export function statementDate(value: string): Date {
  return new Date(`${value}T12:00:00`)
}

/** 1250000 -> "€1,250,000" / "€ 1.250.000" (whole units, as in the statement). */
export function amount(value: number, currency: string, format: Formatters): string {
  return format.number(value, { style: 'currency', currency, maximumFractionDigits: 0 })
}

/** 26 -> "26.0%" / "26,0 %". */
export function percent(value: number, format: Formatters): string {
  return format.number(value / 100, { style: 'percent', minimumFractionDigits: 1, maximumFractionDigits: 1 })
}

