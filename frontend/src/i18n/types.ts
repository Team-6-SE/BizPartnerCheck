import type { en } from './en'

/**
 * The shape of the English texts with every text as a string. de.ts must have exactly this
 * shape: a missing or extra German key is a type error, so `npm run build` fails (S9.2).
 */
export type Messages<T = typeof en> = {
  -readonly [K in keyof T]: T[K] extends string ? string : Messages<T[K]>
}
