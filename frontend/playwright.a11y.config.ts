import { defineConfig, devices, type Project } from '@playwright/test'

/**
 * Accessibility and browser checks (S9.3), run in CI: the production build with a fake backend
 * (a11y/mock-api.ts), so no Keycloak, API or database is needed. See docs/accessibility.md.
 *
 * - pages.spec.ts: axe on every main page (Chromium, desktop and phone size).
 * - flows.spec.ts: the main flows with the keyboard only (desktop: Chromium, Firefox, WebKit) and
 *   with touch on every phone, foldable and tablet size below, in WebKit (Safari and every iOS
 *   browser) and Chromium (Chrome, Edge, Android).
 */
const PORT = 4173

type Device = Project['use'] & {}

/** A touch screen of the given size, based on a real device of the same engine. */
function screen(base: Device, width: number, height: number): Device {
  return { ...base, viewport: { width, height }, screen: { width, height } }
}

const IPHONE = devices['iPhone 16']
const ANDROID = devices['Pixel 7']

/**
 * Screen classes for the touch flows. Sizes are CSS pixels of the browser's viewport.
 * iPhone Duo: screen sizes from Xcode's device profile (iPhone Duo.simdevicetype, capabilities.plist):
 * outer screen 1398 × 2034 px, inner screen 2853 × 2007 px (used wide, book fold), both at 3×,
 * so 466 × 678 and 951 × 669 points. Viewports measured in Safari on the iOS 27.2 Duo simulator:
 * folded 382 × 580 (Safari's buttons take a column on the right), open 951 × 537, open and turned
 * upright 669 × 819. Half open gives the same viewport as open (iOS does not split the page).
 */
const TOUCH_DEVICES: [name: string, device: Device][] = [
  // Foldable, folded: narrow cover screen.
  ['fold-cover-chromium', screen(ANDROID, 280, 653)],
  ['fold-cover-webkit', screen(IPHONE, 280, 653)],
  // Small phones.
  ['small-chromium', devices['Galaxy S9+']], // 320 × 658
  ['small-webkit', devices['iPhone SE']], // 320 × 568
  ['small-webkit-375', devices['iPhone SE (3rd gen)']], // 375 × 667
  // Standard phones.
  ['phone-chromium', devices['Pixel 7']], // 412 × 839
  ['phone-webkit', devices['iPhone 16']], // 393 × 659
  // Large phones.
  ['large-chromium', devices['Pixel 8 Pro']], // 448 × 921
  ['large-webkit', devices['iPhone 17 Pro Max']], // 440 × 763
  // Foldable, open: near-square inner screen.
  ['fold-open-chromium', devices['Galaxy Z Fold 7']], // 984 × 1016
  ['fold-open-webkit', screen(IPHONE, 820, 900)],
  // iPhone Duo (see above): folded, open (held wide and turned upright; half open is the same as open).
  ['duo-folded-webkit', screen(IPHONE, 382, 580)],
  ['duo-open-webkit', screen(IPHONE, 951, 537)],
  ['duo-open-upright-webkit', screen(IPHONE, 669, 819)],
  // Tablets.
  ['tablet-chromium', devices['Galaxy Tab S9']], // 640 × 1024
  ['tablet-webkit', devices['iPad Pro 11']], // 834 × 1194
  // Phones in landscape.
  ['landscape-chromium', devices['Pixel 7 landscape']],
  ['landscape-webkit', devices['iPhone 16 landscape']],
]

const touchProjects: Project[] = TOUCH_DEVICES.map(([name, device]) => ({
  name,
  use: device,
  // The standard phone also runs axe (pages.spec.ts); the others run the touch flows.
  testMatch: name === 'phone-chromium' ? ['flows.spec.ts', 'pages.spec.ts'] : 'flows.spec.ts',
}))

export default defineConfig({
  testDir: './a11y',
  timeout: 30_000,
  fullyParallel: true,
  forbidOnly: Boolean(process.env.CI),
  retries: process.env.CI ? 1 : 0,
  reporter: process.env.CI ? [['list'], ['html', { open: 'never', outputFolder: 'playwright-report-a11y' }]] : 'list',
  use: {
    baseURL: `http://localhost:${PORT}`,
    trace: 'retain-on-failure',
  },
  webServer: {
    command: `npm run build && npx vite preview --port ${PORT} --strictPort`,
    url: `http://localhost:${PORT}`,
    reuseExistingServer: !process.env.CI,
    timeout: 180_000,
  },
  projects: [
    { name: 'chromium', use: { ...devices['Desktop Chrome'] } },
    // Firefox and WebKit (Safari's engine) run the flows; axe results do not depend on the engine.
    // Firefox has no phone mode in Playwright, so it stays desktop.
    { name: 'firefox', use: { ...devices['Desktop Firefox'] }, testMatch: 'flows.spec.ts' },
    { name: 'webkit', use: { ...devices['Desktop Safari'] }, testMatch: 'flows.spec.ts' },
    ...touchProjects,
  ],
})
