/**
 * The main flows with the keyboard only (S9.3, T9.3.2), in Chromium, Firefox and WebKit (Safari),
 * and with taps on phone sizes (T9.3.4). The fake backend is in mock-api.ts.
 */
import { expect, test, type Locator, type Page } from '@playwright/test'

import { mockApi, unmockedCalls, RUN_ID, signInAsAdmin } from './mock-api'

// Otherwise a page could pass while it only shows "The request failed".
test.afterEach(({ page }) => {
  expect(unmockedCalls(page), 'API calls without a mock answer (a11y/mock-api.ts)').toEqual([])
})

/**
 * Safari on macOS only moves between form fields with Tab; links and buttons need Option+Tab
 * (or "Press Tab to highlight each item" in Safari's settings). Elsewhere, and in CI, it is Tab.
 */
let tabKey = 'Tab'

test.beforeEach(async ({ page, browserName }) => {
  tabKey = browserName === 'webkit' && process.platform === 'darwin' ? 'Alt+Tab' : 'Tab'
  await page.addInitScript(() => window.localStorage.setItem('bizpartnercheck.language', 'en'))
  await mockApi(page)
})

/** Presses Tab until `target` has the focus, and checks that the focus can be seen. */
async function tabTo(page: Page, target: Locator, maxPresses = 60) {
  for (let press = 0; press < maxPresses; press++) {
    if (await target.evaluate((element) => element === document.activeElement)) {
      expect(await target.evaluate((element) => element.matches(':focus-visible')), 'focus is visible').toBe(true)
      return
    }
    await page.keyboard.press(tabKey)
  }
  throw new Error(`Tab never reached ${target.toString()}`)
}

test.describe('keyboard only', () => {
  test.skip(({ isMobile }) => isMobile, 'Phones have no keyboard; see "phone" below.')

  test('a first check: skip link, menu, form, result', async ({ page }) => {
    await signInAsAdmin(page)
    await page.goto('/')
    await expect(page.getByRole('heading', { level: 1 })).toBeVisible()

    // The first Tab reaches the skip link; it moves the focus past the menu.
    await page.keyboard.press(tabKey)
    const skip = page.getByRole('link', { name: 'Skip to Content' })
    await expect(skip).toBeFocused()
    await expect(skip).toBeInViewport()

    await tabTo(page, page.getByRole('link', { name: 'New Check' }).first())
    await page.keyboard.press('Enter')
    await expect(page).toHaveURL('/checks/new')

    const vat = page.getByLabel('VAT number')
    await tabTo(page, vat)
    await page.keyboard.type('ATU12345678')
    await tabTo(page, page.getByRole('button', { name: 'Run check' }))
    await page.keyboard.press('Enter')

    await expect(page).toHaveURL(`/checks/${RUN_ID}`)
    await expect(page.getByRole('heading', { level: 1 })).toHaveText(/Check Result/)
    // Screen readers hear the result (a live region), not only see it.
    await expect(page.getByRole('status').filter({ hasText: /^Overall result: / })).toHaveCount(1)
    await expect(page.getByText('HFU found something a person must review.').filter({ visible: true }).first()).toBeVisible()
  })

  test('the account menu opens, is used and closes with the keyboard', async ({ page }) => {
    await signInAsAdmin(page)
    await page.goto('/partners')
    const account = page.getByRole('button', { name: /Anna Admin/ })
    await tabTo(page, account)
    await page.keyboard.press('Enter')
    const menu = page.getByRole('menu')
    await expect(menu).toBeVisible()
    await expect(page.getByRole('menuitem').first()).toBeFocused()

    await page.keyboard.press('Escape')
    await expect(menu).toBeHidden()
    // The focus goes back where it was, so the user does not lose their place.
    await expect(account).toBeFocused()
  })

  test('the language can be switched with the keyboard on a legal page', async ({ page }) => {
    await page.goto('/privacy')
    await tabTo(page, page.getByRole('button', { name: 'Deutsch' }))
    await page.keyboard.press('Enter')
    await expect(page.getByRole('heading', { level: 1 })).toHaveText('Datenschutzerklärung')
    await expect(page.locator('html')).toHaveAttribute('lang', 'de')

    await tabTo(page, page.getByRole('link', { name: 'Impressum' }).last())
    await page.keyboard.press('Enter')
    await expect(page).toHaveURL('/imprint')
  })

  test('a partner is opened from the list with the keyboard', async ({ page }) => {
    await signInAsAdmin(page)
    await page.goto('/partners')
    await tabTo(page, page.getByRole('link', { name: 'View details of Muster Bau GmbH' }))
    await page.keyboard.press('Enter')
    await expect(page).toHaveURL(/\/partners\/[0-9a-f-]+$/)
    await expect(page.getByRole('heading', { level: 1 })).toHaveText('Muster Bau GmbH')
  })
})

test.describe('phone', () => {
  test.skip(({ isMobile }) => !isMobile, 'Only on phones, foldables and tablets (playwright.a11y.config.ts).')

  test('a first check with taps, menu in the side sheet', async ({ page }) => {
    await signInAsAdmin(page)
    await page.goto('/')
    await expect(page.getByRole('heading', { level: 1 })).toBeVisible()
    // No horizontal scrolling on a phone.
    expect(await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth)).toBe(true)

    // Under 768 px the menu is a sheet behind "Toggle Sidebar"; wider (tablet, open foldable,
    // landscape) it is the normal sidebar.
    const newCheck = page.getByRole('link', { name: 'New Check' }).filter({ visible: true }).first()
    const sheet = page.getByRole('dialog', { name: 'Sidebar' })
    if ((await newCheck.count()) === 0) {
      // The header's menu button (the sidebar's edge rail has the same name).
      await page.locator('header').getByRole('button', { name: 'Toggle Sidebar' }).tap()
      await expect(sheet).toBeVisible()
    }
    await newCheck.tap()
    await expect(page).toHaveURL('/checks/new')
    // The sheet closes once a page is chosen, so it does not cover the form.
    await expect(sheet).toBeHidden()

    await page.getByLabel('VAT number').fill('ATU12345678')
    await page.getByRole('button', { name: 'Run check' }).tap()
    await expect(page).toHaveURL(`/checks/${RUN_ID}`)
    await expect(page.getByText('HFU found something a person must review.').filter({ visible: true }).first()).toBeVisible()
    expect(await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth)).toBe(true)
  })

  test('the landing page and the legal pages fit the screen', async ({ page }) => {
    for (const path of ['/', '/register', '/sign-in', '/privacy']) {
      await page.goto(path)
      await expect(page.getByRole('heading', { level: 1 }).first()).toBeVisible()
      expect(
        await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth),
        `${path} has no horizontal scrolling`,
      ).toBe(true)
    }
  })
})
