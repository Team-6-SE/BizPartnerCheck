/**
 * Automated accessibility checks (S9.3, T9.3.1): axe on every main page, in English and German.
 * Fails on serious and critical WCAG 2.1 A/AA violations; minor and moderate ones are printed.
 */
import AxeBuilder from '@axe-core/playwright'
import { expect, test, type Page } from '@playwright/test'

import { mockApi, unmockedCalls, PARTNER_ID, RUN_ID, signInAsAdmin } from './mock-api'

const WCAG_TAGS = ['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa']
const BLOCKING = new Set(['serious', 'critical'])

const PUBLIC_PAGES = ['/', '/register', '/sign-in', '/imprint', '/privacy', '/terms']
const APP_PAGES = [
  '/',
  '/partners',
  `/partners/${PARTNER_ID}`,
  '/checks/new',
  `/checks/${RUN_ID}`,
  '/checks',
  '/settings/organization',
  '/settings/users',
  '/settings/api-tokens',
  '/settings/security-log',
]

async function setLanguage(page: Page, language: 'en' | 'de') {
  await page.addInitScript((value) => window.localStorage.setItem('bizpartnercheck.language', value), language)
}

/** Waits until the page shows its content (heading, no loading placeholders). */
async function ready(page: Page) {
  await expect(page.getByRole('heading', { level: 1 }).first()).toBeVisible()
  await expect(page.locator('[data-slot="skeleton"]')).toHaveCount(0)
  // Entry animations: check the final colours, not a half-faded frame.
  await page.waitForTimeout(600)
}

async function expectNoSeriousViolations(page: Page) {
  const { violations } = await new AxeBuilder({ page }).withTags(WCAG_TAGS).analyze()
  for (const violation of violations) {
    const where = violation.nodes.map((node) => `    ${node.target.join(' ')}: ${node.failureSummary?.split('\n')[1]?.trim() ?? ''}`)
    console.log(`[${violation.impact}] ${violation.id}: ${violation.help} (${page.url()})\n${where.join('\n')}`)
  }
  const blocking = violations.filter((violation) => BLOCKING.has(violation.impact ?? ''))
  expect(
    blocking.map((violation) => `${violation.id} (${violation.nodes.length}×): ${violation.help}`),
    'serious or critical WCAG 2.1 AA violations',
  ).toEqual([])
}

// Otherwise a page could pass while it only shows "The request failed".
test.afterEach(({ page }) => {
  expect(unmockedCalls(page), 'API calls without a mock answer (a11y/mock-api.ts)').toEqual([])
})

for (const language of ['en', 'de'] as const) {
  test.describe(`signed out, ${language}`, () => {
    for (const path of PUBLIC_PAGES) {
      test(`${path} has no serious accessibility issues`, async ({ page }) => {
        await setLanguage(page, language)
        await mockApi(page)
        await page.goto(path)
        await ready(page)
        await expect(page.locator('html')).toHaveAttribute('lang', language)
        await expectNoSeriousViolations(page)
      })
    }
  })

  test.describe(`signed in, ${language}`, () => {
    for (const path of APP_PAGES) {
      test(`${path} has no serious accessibility issues`, async ({ page }) => {
        await setLanguage(page, language)
        await signInAsAdmin(page)
        await mockApi(page)
        await page.goto(path)
        await ready(page)
        await expectNoSeriousViolations(page)
      })
    }
  })
}

// Dark mode (Settings → Appearance): the same pages, English only (the colours do not depend on the language).
test.describe('signed in, dark mode', () => {
  for (const path of APP_PAGES) {
    test(`${path} has no serious accessibility issues`, async ({ page }) => {
      await page.addInitScript(() => window.localStorage.setItem('bizpartnercheck.theme', 'dark'))
      await setLanguage(page, 'en')
      await signInAsAdmin(page)
      await mockApi(page)
      await page.goto(path)
      await ready(page)
      await expect(page.locator('html')).toHaveClass(/dark/)
      await expectNoSeriousViolations(page)
    })
  }
})

// WCAG 1.4.10 (reflow): usable at 320 CSS pixels (= 1280 px zoomed to 400 %) without scrolling sideways.
// WCAG 2.4.2: every page has its own title, so tabs and the history can be told apart.
test.describe('reflow at 320 px and page titles', () => {
  test.use({ viewport: { width: 320, height: 640 } })

  for (const [signedIn, paths] of [
    [false, PUBLIC_PAGES],
    [true, APP_PAGES],
  ] as const) {
    for (const path of paths) {
      test(`${signedIn ? 'signed in' : 'signed out'} ${path} fits 320 px and has a title`, async ({ page }) => {
        await setLanguage(page, 'en')
        if (signedIn) await signInAsAdmin(page)
        await mockApi(page)
        await page.goto(path)
        await ready(page)
        const overflow = await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth)
        expect(overflow, 'pixels of sideways scrolling').toBeLessThanOrEqual(0)
        await expect(page).toHaveTitle(/\S+ · BizPartnerCheck|BizPartnerCheck: /)
      })
    }
  }
})
