/**
 * Who runs BizPartnerCheck (S9.4). Used by the imprint, the privacy notice and the terms.
 * Name, institution and address are texts (legal.operator in src/i18n), because they differ
 * by language; what stays the same in every language is kept here.
 */
/**
 * Contact address in the imprint, privacy notice and terms. Set at build time with
 * VITE_LEGAL_CONTACT_EMAIL (the team's business mailbox, docs/email-setup.md); the
 * fallback is only for local development.
 */
export const LEGAL_CONTACT_EMAIL =
  import.meta.env.VITE_LEGAL_CONTACT_EMAIL?.trim() || '25imc11517@fh-krems.ac.at'

/** Date of the current version of the legal texts; change it with every change to them. */
export const LEGAL_TEXTS_UPDATED = '2026-12-08'

export const LEGAL_PAGES = ['imprint', 'privacy', 'terms'] as const

export type LegalPageKind = (typeof LEGAL_PAGES)[number]

/** Paths of the public legal pages, also linked from Keycloak's sign-in pages. */
export const LEGAL_PATHS: Record<LegalPageKind, string> = {
  imprint: '/imprint',
  privacy: '/privacy',
  terms: '/terms',
}
