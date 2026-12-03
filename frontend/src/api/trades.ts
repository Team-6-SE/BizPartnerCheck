import { request } from './client'

/** A trade a check can require (S4.7, backend app/checks/licences.py). */
export type Trade = {
  id: string
  /** German name as in the Gewerbeordnung and GISA, e.g. "Baumeister". */
  name: string
  /** English label, e.g. "Master builder". */
  label: string
}

export function listTrades(): Promise<Trade[]> {
  return request<Trade[]>('/trades')
}
