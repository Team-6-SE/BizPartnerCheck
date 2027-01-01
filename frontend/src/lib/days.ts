/** First day of the month of `date` in the user's time zone, as "YYYY-MM-DD" (history filter). */
export function firstDayOfMonth(date: Date): string {
  return `${date.getFullYear()}-${String(date.getMonth() + 1).padStart(2, '0')}-01`
}
