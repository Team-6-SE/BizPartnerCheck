/** German texts (S9.2). Must have exactly the keys of en.ts, or the build fails. */
import * as app from './de/app'
import * as checks from './de/checks'
import * as common from './de/common'
import * as results from './de/results'
import * as settings from './de/settings'
import * as admin from './de/admin'
import * as landing from './de/landing'
import * as legal from './de/legal'
import type { Messages } from './types'

export const de: Messages = {
  ...common,
  ...app,
  ...checks,
  ...results,
  ...settings,
  ...admin,
  ...landing,
  ...legal,
}
