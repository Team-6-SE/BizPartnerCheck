import 'i18next'

import type { en } from './en'

// Typed keys: t('partners.titel') is a type error, so a misspelt key fails the build.
declare module 'i18next' {
  interface CustomTypeOptions {
    defaultNS: 'translation'
    resources: { translation: typeof en }
  }
}
