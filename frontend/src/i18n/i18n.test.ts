import { describe, expect, it } from 'vitest'

import { de } from './de'
import { en } from './en'

type Tree = { [key: string]: string | Tree }

/** "partners.title" → text, for every text in the tree. */
function flatten(tree: Tree, prefix = ''): Map<string, string> {
  const result = new Map<string, string>()
  for (const [key, value] of Object.entries(tree)) {
    const path = prefix ? `${prefix}.${key}` : key
    if (typeof value === 'string') result.set(path, value)
    else for (const [inner, text] of flatten(value, path)) result.set(inner, text)
  }
  return result
}

function placeholders(text: string): string[] {
  return [...text.matchAll(/\{\{\s*(\w+)\s*\}\}/g)].map((match) => match[1]).sort()
}

/** Everything that differs between the two languages; empty when they match. */
function compareTranslations(english: Tree, german: Tree): string[] {
  const enTexts = flatten(english)
  const deTexts = flatten(german)
  const problems: string[] = []
  for (const [key, text] of enTexts) {
    const translated = deTexts.get(key)
    if (translated === undefined) problems.push(`missing in German: ${key}`)
    else if (!translated.trim()) problems.push(`empty in German: ${key}`)
    else if (placeholders(text).join() !== placeholders(translated).join())
      problems.push(`other placeholders in German: ${key}`)
  }
  for (const key of deTexts.keys()) {
    if (!enTexts.has(key)) problems.push(`missing in English: ${key}`)
  }
  for (const [key, text] of enTexts) {
    if (!text.trim()) problems.push(`empty in English: ${key}`)
  }
  return problems
}

describe('translations (S9.2)', () => {
  it('has every English text in German, with the same placeholders', () => {
    expect(compareTranslations(en, de)).toEqual([])
  })

  it('notices a removed German text', () => {
    const german = structuredClone(de) as unknown as Tree
    delete (german.partners as Tree).title
    expect(compareTranslations(en, german)).toEqual(['missing in German: partners.title'])
  })

  it('notices a German text without its placeholder', () => {
    const german = structuredClone(de) as unknown as Tree
    ;(german.partners as Tree).added = 'Partner hinzugefügt.'
    expect(compareTranslations(en, german)).toEqual(['other placeholders in German: partners.added'])
  })

  it('notices a German text that is not in English', () => {
    const german = structuredClone(de) as unknown as Tree
    ;(german.common as Tree).extra = 'Zusätzlich'
    expect(compareTranslations(en, german)).toEqual(['missing in English: common.extra'])
  })
})
