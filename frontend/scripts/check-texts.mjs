#!/usr/bin/env node
/**
 * Fails when a screen still has hard-coded text instead of a translation (S9.2, T9.2.2).
 *
 * oxlint (react/jsx-no-literals, see .oxlintrc.json) already finds text between JSX tags.
 * This script finds the rest:
 *   - text in attributes people read or hear: title, placeholder, aria-label, alt, …
 *   - sentences in string literals, e.g. an error message in a .ts file.
 * Texts belong in src/i18n/en/*.ts and src/i18n/de/*.ts.
 *
 * Usage: node scripts/check-texts.mjs [directory]   (default: src)
 */
import { readdirSync, readFileSync, statSync } from 'node:fs'
import { join, relative, sep } from 'node:path'

const root = process.argv[2] ?? 'src'

/** Not for people to read, or the same in every language. */
const SKIP_DIRS = new Set(['i18n', 'node_modules'])
const SKIP_FILE = /\.(test|spec)\.tsx?$|\.d\.ts$/

/** Names, numbers and examples that stay the same in German and English. */
const ALLOWED = new Set([
  'BizPartnerCheck',
  'VIES',
  'BMF',
  'HFU',
  'GISA',
  'Firmenbuch',
  'Muster Bau',
  'ATU12345678',
  'ATU12345678…',
  'FN 123456a…',
  'Baumeister, Elektrotechnik…',
])

const ATTRIBUTES = ['title', 'description', 'placeholder', 'aria-label', 'aria-description', 'alt', 'label', 'tooltip']
const attributePattern = new RegExp(`\\b(${ATTRIBUTES.join('|')})="([^"]*)"`, 'g')

// "Something went wrong." or 'Please try again!': at least three words, starts with a
// capital letter and ends like a sentence.
const sentencePattern = /(['"`])([A-ZÄÖÜ][^'"`\n${}]*?\s[^'"`\n${}]*?\s[^'"`\n${}]*?[.!?…])\1/g

function* files(dir) {
  for (const name of readdirSync(dir)) {
    const path = join(dir, name)
    if (statSync(path).isDirectory()) {
      if (!SKIP_DIRS.has(name)) yield* files(path)
    } else if (/\.tsx?$/.test(name) && !SKIP_FILE.test(name)) {
      yield path
    }
  }
}

function isText(value) {
  return /\p{L}{2}/u.test(value) && !ALLOWED.has(value.trim())
}

/** Comments are for developers: blank them out, keeping the line numbers. */
function withoutComments(source) {
  return source
    .replace(/\/\*[\s\S]*?\*\//g, (comment) => comment.replace(/[^\n]/g, ' '))
    .replace(/(^|[^:'"`])\/\/.*$/gm, (_, before) => before)
}

const problems = []
for (const path of files(root)) {
  const source = withoutComments(readFileSync(path, 'utf8'))
  const lineOf = (index) => source.slice(0, index).split('\n').length
  const report = (index, text) => problems.push(`${relative('.', path).split(sep).join('/')}:${lineOf(index)}  ${text}`)

  if (path.endsWith('.tsx')) {
    for (const match of source.matchAll(attributePattern)) {
      if (isText(match[2])) report(match.index, `${match[1]}="${match[2]}"`)
    }
  }
  for (const match of source.matchAll(sentencePattern)) {
    if (isText(match[2])) report(match.index, match[0])
  }
}

if (problems.length > 0) {
  console.error(`Hard-coded text found (${problems.length}). Move it to src/i18n/en and src/i18n/de:\n`)
  for (const problem of problems) console.error(`  ${problem}`)
  process.exit(1)
}
console.log('No hard-coded text found.')
