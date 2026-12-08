import { CircleCheckIcon, CircleHelpIcon, CircleXIcon } from 'lucide-react'

import type { RequiredLicence } from '@/api/check-runs'
import { requiredSummary } from '@/lib/required-licences'
import { cn } from '@/lib/utils'
import { useTranslation } from 'react-i18next'

/** S4.7: the trades the job needs, each held / missing / unknown (icon + word, never colour alone). */

const STATE = {
  held: {
    Icon: CircleCheckIcon,
    icon: 'text-emerald-700 dark:text-emerald-400',
  },
  missing: {
    Icon: CircleXIcon,
    icon: 'text-destructive',
  },
  unknown: {
    Icon: CircleHelpIcon,
    icon: 'text-amber-700 dark:text-amber-400',
  },
} as const

export function RequiredLicences({ items, waiting = false }: { items: RequiredLicence[]; waiting?: boolean }) {
  const { t } = useTranslation()
  if (!items.length) return null
  const missing = items.some((item) => item.state === 'missing')
  return (
    <section
      aria-labelledby="required-title"
      className={cn(
        'flex flex-col gap-3 rounded-xl border p-5',
        missing && !waiting && 'border-destructive/50 bg-destructive/5',
      )}
    >
      <div className="flex flex-col gap-1">
        <h2 id="required-title" className="font-heading text-lg font-semibold">
          {t('requiredLicences.title')}
        </h2>
        <p className="text-sm text-muted-foreground">
          {waiting ? t('requiredLicences.waitingForGisa') : requiredSummary(items)}
        </p>
      </div>
      <ul className="flex flex-col divide-y">
        {items.map((item) => {
          const state = STATE[item.state]
          return (
            <li key={item.trade} className="flex items-start gap-3 py-2.5 first:pt-0 last:pb-0">
              <state.Icon aria-hidden className={cn('mt-0.5 size-5 shrink-0', state.icon)} />
              <div className="flex min-w-0 flex-col gap-0.5">
                <p className="text-sm">
                  <span className="font-medium">{item.name}</span>{' '}
                  <span className="text-muted-foreground">({item.label})</span>
                  <span className="sr-only">:</span>{' '}
                  <span className={cn('font-medium', state.icon)}>{waiting ? t('requiredLicences.waiting') : t(`requiredLicences.state.${item.state}`)}</span>
                </p>
                {!waiting && <p className="text-sm text-muted-foreground text-pretty">{item.explanation}</p>}
                {!waiting &&
                  item.licences.map((licence) => (
                    <p key={`${licence.gisa_number}-${licence.trade}`} className="text-xs text-muted-foreground">
                      GISA {licence.gisa_number ?? '—'}: {licence.trade}
                      {licence.state && licence.state !== 'active' ? ` (${licence.state})` : ''}
                    </p>
                  ))}
              </div>
            </li>
          )
        })}
      </ul>
    </section>
  )
}
