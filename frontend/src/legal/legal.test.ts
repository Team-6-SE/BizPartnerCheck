import { describe, expect, it } from 'vitest'

import i18n from '@/i18n'
import { de } from '@/i18n/de'
import { en } from '@/i18n/en'
import { LEGAL_CONTACT_EMAIL, LEGAL_PAGES, LEGAL_TEXTS_UPDATED } from '@/legal/operator'

type Section = { title: string; text?: Record<string, string>; list?: Record<string, string> }

describe('legal pages (S9.4)', () => {
  it.each([
    ['en', en],
    ['de', de],
  ] as const)('every %s section has a title and content', (_language, texts) => {
    for (const page of LEGAL_PAGES) {
      const sections = texts.legal[page].sections as Record<string, Section>
      for (const section of Object.values(sections)) {
        expect(section.title).not.toBe('')
        expect(Object.keys({ ...section.text, ...section.list }).length).toBeGreaterThan(0)
      }
    }
  })

  it('names how to reach the operator', () => {
    // The imprint (§ 5 ECG) and the privacy notice need an e-mail address.
    expect(LEGAL_CONTACT_EMAIL).toMatch(/^[^\s@]+@[^\s@]+\.[^\s@]+$/)
    expect(Number.isNaN(Date.parse(LEGAL_TEXTS_UPDATED))).toBe(false)
  })

  it('lists purposes, data, retention and rights in the privacy notice', () => {
    const sections = Object.keys(en.legal.privacy.sections)
    expect(sections).toEqual(expect.arrayContaining(['purposes', 'categories', 'retention', 'rights']))
  })

  it('uses the result disclaimer in the terms, in both languages (T9.4.3)', async () => {
    for (const language of ['en', 'de'] as const) {
      await i18n.changeLanguage(language)
      const sections = i18n.t('legal.terms.sections', {
        returnObjects: true,
        disclaimer: i18n.t('overall.disclaimer'),
      }) as Record<string, Section>
      expect(sections.results.text?.disclaimer).toBe(i18n.t('overall.disclaimer'))
    }
    await i18n.changeLanguage('en')
  })
})
