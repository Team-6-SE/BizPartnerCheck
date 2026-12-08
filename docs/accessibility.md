# Accessibility and usability (S9.3)

Goal: WCAG 2.1 AA, everything usable with the keyboard only, with screen readers, on phones and in current Chrome,
Firefox, Edge and Safari.

## Automated checks (T9.3.1)

CI job **"Accessibility and browsers"** (`.github/workflows/ci.yml`) runs `npm run test:a11y` in `frontend/`:

| File | What it checks | Browsers |
|---|---|---|
| `a11y/pages.spec.ts` | axe (WCAG 2.0/2.1 A and AA) on every main page: signed out (landing, registration, sign-in, imprint, privacy, terms) and signed in (dashboard, partners, partner, new check, result, history, settings, users, API tokens, security log); English, German and dark mode. **Fails on serious and critical** violations, prints the others. Also: no sideways scrolling at 320 px (WCAG 1.4.10) and a title on every page (2.4.2). | Chromium desktop and phone |
| `a11y/flows.spec.ts` | The main flows **with the keyboard only**: skip link, a first check from the menu to the result, the account menu (opens, Escape closes it, the focus goes back), a partner from the list, switching the language. Every focused element must show its focus (`:focus-visible`). On phones the same check with taps. | Chromium, Firefox, WebKit (Safari), Pixel 7, iPhone 14 |

- **No backend needed:** the tests run against the production build (`vite preview`) with a fake backend and a
  signed-in org admin (`a11y/mock-api.ts`). The fake answers use the app's API types; `npm run test:a11y` type-checks
  them first, so a changed API shape fails instead of testing a stale page. A call without a mock answer fails the
  test, so a page cannot pass while it only shows an error.
- **New page:** add its path to `PUBLIC_PAGES` or `APP_PAGES` in `pages.spec.ts`, and its API answers to `mock-api.ts`.
- **Locally:** `npx playwright install chromium firefox webkit` once, then `npm run test:a11y`. Safari on macOS only
  moves between form fields with Tab; the tests press Option+Tab there, like a Safari user would.

## Manual audit (T9.3.2)

Keyboard test of the main flows and review of the accessibility tree (what a screen reader reads), 8 December 2026.

### Findings

| # | Where | Problem | WCAG | Status |
|---|---|---|---|---|
| 1 | Landing page, "about" sentence | Words not yet scrolled to were at 13 % opacity: 1.3:1 contrast | 1.4.3 | Fixed: at least 50 % (3:1 for large text) |
| 2 | Red text (errors, delete organisation) | 4.3:1 on white | 1.4.3 | Fixed: `--destructive` slightly darker (4.5:1); red buttons gain contrast too |
| 3 | Partner list | Every row's link said only "View details" | 2.4.4 | Fixed: "View details of Muster Bau GmbH" for screen readers; starts with the visible words (2.5.3) |
| 4 | Phone menu | After choosing a page the menu stayed open over it and blocked the page | 2.1.1, usability | Fixed: the menu closes when a page is opened |
| 5 | Check result page | When a running check finished, screen readers heard nothing: the "still asking" status was replaced, not updated | 4.1.3 | Fixed: a live region says "Overall result: …" |

### Checked and fine

- Skip link "Skip to Content" is the first Tab stop and moves past the menu.
- Visible focus on every link, button and field in the flows (tested automatically).
- Menus and dialogs: open with Enter, arrow keys inside, Escape closes, focus returns (Base UI).
- `<html lang>` follows the language; every page has its own title.
- Form errors are announced (`role="alert"`) and fields are marked `aria-invalid`.
- The traffic light is also written in words, never colour
  only (1.4.1).
- Animations follow "reduce motion" (`prefers-reduced-motion`).
- Reflow at 320 px without sideways scrolling, dark mode with sufficient contrast.

### Still to do by a person

A real screen reader pass of the first check (sign in → new check → result → note): **VoiceOver** (Safari, macOS
and iPhone) and **NVDA** (Firefox or Chrome, Windows). Record findings in the table above.

## Browser and device test (T9.3.4)

**Automated** (CI, every pull request). Desktop browsers run the keyboard flows; every touch device runs the phone
flows: a first check by touch, the menu sheet opens and closes after choosing a page, and no sideways scrolling on the
landing page, registration, sign-in, privacy notice and the check result.

| Project | Engine | Viewport (CSS px) | Stands for | Keyboard flows | Touch flows | axe |
|---|---|---|---|---|---|---|
| `chromium` | Chromium | 1280 × 720 | Chrome, Edge (desktop) | ✓ | – | ✓ |
| `firefox` | Firefox | 1280 × 720 | Firefox (desktop) | ✓ | – | – |
| `webkit` | WebKit | 1280 × 720 | Safari (macOS) | ✓ | – | – |
| `fold-cover-chromium` | Chromium | 280 × 653 | Foldable folded, cover screen (Android) | – | ✓ | – |
| `fold-cover-webkit` | WebKit | 280 × 653 | Narrowest cover screen, iOS browsers | – | ✓ | – |
| `small-chromium` | Chromium | 320 × 658 (Galaxy S9+) | Small Android phone | – | ✓ | – |
| `small-webkit` | WebKit | 320 × 568 (iPhone SE 1st gen) | Smallest iPhone | – | ✓ | – |
| `small-webkit-375` | WebKit | 375 × 667 (iPhone SE 3rd gen) | Small iPhone | – | ✓ | – |
| `phone-chromium` | Chromium | 412 × 839 (Pixel 7) | Standard Android phone | – | ✓ | ✓ |
| `phone-webkit` | WebKit | 393 × 659 (iPhone 16) | Standard iPhone (14/15/16) | – | ✓ | – |
| `large-chromium` | Chromium | 448 × 921 (Pixel 8 Pro) | Large Android phone | – | ✓ | – |
| `large-webkit` | WebKit | 440 × 763 (iPhone 17 Pro Max) | Large iPhone (Pro Max) | – | ✓ | – |
| `fold-open-chromium` | Chromium | 984 × 1016 (Galaxy Z Fold 7) | Foldable open, near-square | – | ✓ | – |
| `fold-open-webkit` | WebKit | 820 × 900 | Foldable open, iOS browsers | – | ✓ | – |
| `duo-folded-webkit` | WebKit | 382 × 580 | iPhone Duo folded, outer screen | – | ✓ | – |
| `duo-open-webkit` | WebKit | 951 × 537 | iPhone Duo open or half open, inner screen held wide | – | ✓ | – |
| `duo-open-upright-webkit` | WebKit | 669 × 819 | iPhone Duo open, turned upright | – | ✓ | – |
| `tablet-chromium` | Chromium | 640 × 1024 (Galaxy Tab S9) | Android tablet | – | ✓ | – |
| `tablet-webkit` | WebKit | 834 × 1194 (iPad Pro 11) | iPad | – | ✓ | – |
| `landscape-chromium` | Chromium | Pixel 7, landscape | Android phone turned sideways | – | ✓ | – |
| `landscape-webkit` | WebKit | iPhone 16, landscape | iPhone turned sideways | – | ✓ | – |

- WebKit stands for Safari and for every other iOS browser, which all use WebKit. Chromium stands for Chrome, Edge and
  Android browsers.
- Firefox has no phone mode in Playwright, so it runs on desktop only (and only in CI; it does not start in every
  local sandbox).
- axe results do not depend on the engine or the device, so axe runs on the desktop and one phone size; reflow is
  checked separately at 320 px for every page.
- **iPhone Duo:** screen sizes come from Xcode's device profile (`iPhone Duo.simdevicetype`): outer screen
  1398 × 2034 px, inner screen 2853 × 2007 px, both at 3× (466 × 678 and 951 × 669 points; a book fold). The
  viewports were measured in Safari on the iPhone Duo simulator (iOS 27.2): folded 382 × 580 (Safari's buttons sit
  in a column on the right), open 951 × 537, open and upright 669 × 819. Half open gives the same viewport as open.
  The app was also checked by hand in the simulator, folded, open, half open and upright (landing, registration and
  sign-in): no sideways scrolling, nothing cut off.
- Under 768 px the menu is a sheet behind the menu button; from 768 px (tablets, open foldables, landscape) it is the
  normal sidebar. The touch flow handles both.

**Manual** (real browsers, current versions; fill in when tested):

| Browser / device | Version | Landing + registration | Sign-in | First check | Result + PDF | Settings | Tested by, date |
|---|---|---|---|---|---|---|---|
| Chrome (Windows or macOS) | | | | | | | |
| Edge (Windows) | | | | | | | |
| Firefox (Windows or macOS) | | | | | | | |
| Safari (macOS) | | | | | | | |
| Safari (iPhone) | | | | | | | |
| Chrome (Android phone) | | | | | | | |

## Usability test (T9.3.3)

Acceptance: 3 people new to BizPartnerCheck complete a first check within 5 minutes without help.

**Plan**

- **Participants:** 3 people who have never seen BizPartnerCheck, ideally from accounting or purchasing.
- **Setup:** staging or a local stack, a fresh demo account, screen recording with consent, a stopwatch.
- **Task (read out, then no help):** "You want to work with the company with VAT number ATU… Find out with
  BizPartnerCheck whether there is anything against it, and note your decision."
- **Measure:** time from the dashboard to the result, mistakes and hesitations, whether the result was understood
  (ask: "What does the result mean for you?"), and one thing they would change.
- **Pass:** all 3 reach the result in under 5 minutes without help.

**Results** (fill in)

| Participant | Background | Time to result | Without help? | Understood the result? | Problems seen | Changes made |
|---|---|---|---|---|---|---|
| P1 | | | | | | |
| P2 | | | | | | |
| P3 | | | | | | |
