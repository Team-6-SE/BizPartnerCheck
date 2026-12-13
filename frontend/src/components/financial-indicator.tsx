import { CircleCheckIcon, CircleHelpIcon, TriangleAlertIcon } from 'lucide-react'
import { useTranslation } from 'react-i18next'

import type { FinancialIndicator as Indicator, FinancialState } from '@/api/check-runs'
import { useFormat } from '@/i18n/format'
import { amount, percent, statementDate } from '@/lib/financial-indicator'
import { cn } from '@/lib/utils'

/**
 * S8.2: the financial risk indicator with the figures and the year of the statement it is
 * based on. Information next to the result: it never changes the overall traffic light.
 * "No data" is shown as unknown, never as low risk (icon + word, never colour alone).
 */

const STATE: Record<FinancialState, { Icon: typeof CircleCheckIcon; icon: string; box: string }> = {
  RISK: {
    Icon: TriangleAlertIcon,
    icon: 'text-amber-700 dark:text-amber-400',
    box: 'border-amber-500/50 bg-amber-500/5',
  },
  NO_SIGNS: {
    Icon: CircleCheckIcon,
    icon: 'text-emerald-700 dark:text-emerald-400',
    box: '',
  },
  NO_DATA: {
    Icon: CircleHelpIcon,
    icon: 'text-muted-foreground',
    box: 'border-dashed',
  },
}

export function FinancialIndicator({ indicator }: { indicator: Indicator | null | undefined }) {
  const { t } = useTranslation()
  const format = useFormat()
  if (!indicator) return null
  const state = STATE[indicator.state]
  const statement = indicator.statement
  return (
    <section aria-labelledby="financial-title" className={cn('flex flex-col gap-3 rounded-xl border p-5', state.box)}>
      <div className="flex flex-col gap-1">
        <h2 id="financial-title" className="font-heading text-lg font-semibold">
          {t('financialIndicator.title')}
        </h2>
        <p className="text-sm text-muted-foreground">{t('financialIndicator.info')}</p>
      </div>
      <p className="flex items-center gap-2 font-medium">
        <state.Icon aria-hidden className={cn('size-5 shrink-0', state.icon)} />
        <span className={state.icon}>{t(`financialIndicator.state.${indicator.state}`)}</span>
        {statement && (
          <span className="text-muted-foreground">
            ({t('financialIndicator.statementYear')} {statement.fiscal_year})
          </span>
        )}
      </p>
      {indicator.signals.length > 0 ? (
        <ul className="flex list-disc flex-col gap-1 pl-5 text-sm text-pretty">
          {indicator.signals.map((signal) => (
            <li key={signal.code}>{signal.explanation}</li>
          ))}
        </ul>
      ) : (
        <p className="text-sm text-pretty">{indicator.explanation}</p>
      )}
      {statement && (
        <dl className="grid grid-cols-[auto_1fr] gap-x-4 gap-y-1 text-sm">
          <dt className="text-muted-foreground">{t('financialIndicator.statementYear')}</dt>
          <dd>{statement.fiscal_year}</dd>
          <dt className="text-muted-foreground">{t('financialIndicator.balanceSheetDate')}</dt>
          <dd>
            <time dateTime={statement.balance_sheet_date}>{format.date(statementDate(statement.balance_sheet_date))}</time>
          </dd>
          <dt className="text-muted-foreground">{t('financialIndicator.filedAt')}</dt>
          <dd>
            {statement.filed_at ? (
              <time dateTime={statement.filed_at}>{format.date(statementDate(statement.filed_at))}</time>
            ) : (
              t('financialIndicator.notKnown')
            )}
          </dd>
          <dt className="text-muted-foreground">{t('financialIndicator.filingDue')}</dt>
          <dd>
            <time dateTime={statement.filing_due_on}>{format.date(statementDate(statement.filing_due_on))}</time>
          </dd>
          <dt className="text-muted-foreground">{t('financialIndicator.equity')}</dt>
          <dd className="tabular-nums">{amount(statement.equity, statement.currency, format)}</dd>
          <dt className="text-muted-foreground">{t('financialIndicator.totalAssets')}</dt>
          <dd className="tabular-nums">{amount(statement.total_assets, statement.currency, format)}</dd>
          <dt className="text-muted-foreground">{t('financialIndicator.equityRatio')}</dt>
          <dd className="tabular-nums">
            {statement.equity_ratio_percent === null
              ? t('financialIndicator.notKnown')
              : percent(statement.equity_ratio_percent, format)}
          </dd>
        </dl>
      )}
      <p className="text-xs text-muted-foreground">
        {t('financialIndicator.thresholds', {
          ratio: percent(indicator.thresholds.equity_ratio_min_percent, format),
          months: indicator.thresholds.filing_deadline_months,
        })}
        <br />
        {t('financialIndicator.source')}: {indicator.source}
        {indicator.fake && <> ({t('financialIndicator.sampleData')})</>}
      </p>
    </section>
  )
}
