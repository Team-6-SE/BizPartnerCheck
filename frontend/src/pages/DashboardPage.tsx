import { useEffect, useState } from 'react'
import { ArrowRightIcon, HistoryIcon, SearchCheckIcon } from 'lucide-react'
import { Link } from 'react-router'

import { type HistoryItem, listHistory } from '@/api/history'
import { listPartners } from '@/api/partners'
import { OverallBadge } from '@/components/overall-result'
import { PageHeader } from '@/components/page-header'
import { Button } from '@/components/ui/button'
import {
  Card,
  CardContent,
  CardDescription,
  CardFooter,
  CardHeader,
  CardTitle,
} from '@/components/ui/card'
import {
  Empty,
  EmptyContent,
  EmptyDescription,
  EmptyHeader,
  EmptyMedia,
  EmptyTitle,
} from '@/components/ui/empty'
import { Skeleton } from '@/components/ui/skeleton'
import { useTranslation } from 'react-i18next'
import { canStartChecks, useRoles } from '@/auth/roles'
import { useFormat } from '@/i18n/format'
import { firstDayOfMonth } from '@/lib/days'

const RECENT_CHECKS = 5

/** null while loading, 'error' when the API did not answer. */
type Loaded<T> = T | null | 'error'

export function DashboardPage() {
  const [partnerCount, setPartnerCount] = useState<Loaded<number>>(null)
  const [checksThisMonth, setChecksThisMonth] = useState<Loaded<number>>(null)
  const [needsAttention, setNeedsAttention] = useState<Loaded<number>>(null)
  const [recent, setRecent] = useState<Loaded<HistoryItem[]>>(null)
  const [from] = useState(() => firstDayOfMonth(new Date()))
  const mayCheck = canStartChecks(useRoles())
  const { t } = useTranslation()

  useEffect(() => {
    const controller = new AbortController()
    const { signal } = controller
    function load<T>(answer: Promise<T>, set: (value: T | 'error') => void) {
      answer.then((value) => !signal.aborted && set(value)).catch(() => !signal.aborted && set('error'))
    }
    const total = (page: { total: number }) => page.total
    load(listPartners().then(total), setPartnerCount)
    load(listHistory({ from, pageSize: 1 }, signal).then(total), setChecksThisMonth)
    load(listHistory({ from, overall: ['YELLOW', 'RED'], pageSize: 1 }, signal).then(total), setNeedsAttention)
    load(listHistory({ pageSize: RECENT_CHECKS }, signal).then((page) => page.items), setRecent)
    return () => controller.abort()
  }, [from])

  return (
    <div className="flex flex-col gap-6">
      <PageHeader
        title={t('dashboard.title')}
        description={t('dashboard.description')}
        actions={
          mayCheck && (
            <Button nativeButton={false} render={<Link to="/checks/new" viewTransition />}>
              <SearchCheckIcon data-icon="inline-start" />
              {t('newCheck.title')}
            </Button>
          )
        }
      />

      <div className="grid gap-4 sm:grid-cols-3">
        <StatCard label={t('partners.title')} value={partnerCount} to="/partners" link={t('dashboard.managePartners')} />
        <StatCard
          label={t('dashboard.checksThisMonth')}
          value={checksThisMonth}
          to={`/checks?from=${from}`}
          link={t('dashboard.openHistory')}
        />
        <StatCard label={t('dashboard.needsAttention')} value={needsAttention} hint={t('dashboard.needsAttentionHint')} />
      </div>

      <Card>
        <CardHeader>
          <CardTitle>
            <h2>{t('dashboard.recent')}</h2>
          </CardTitle>
          <CardDescription>{t('dashboard.recentHint')}</CardDescription>
        </CardHeader>
        <CardContent>
          <RecentChecks recent={recent} mayCheck={mayCheck} />
        </CardContent>
      </Card>
    </div>
  )
}

function RecentChecks({ recent, mayCheck }: { recent: Loaded<HistoryItem[]>; mayCheck: boolean }) {
  const { t } = useTranslation()
  const format = useFormat()
  if (recent === null) return <Skeleton className="h-24 w-full" />
  if (recent === 'error') return <p className="text-sm text-muted-foreground">{t('dashboard.loadFailed')}</p>
  if (recent.length === 0) {
    return (
      <Empty className="border">
        <EmptyHeader>
          <EmptyMedia variant="icon">
            <HistoryIcon />
          </EmptyMedia>
          <EmptyTitle>{t('dashboard.noChecks')}</EmptyTitle>
          <EmptyDescription>{t('dashboard.noChecksHint')}</EmptyDescription>
        </EmptyHeader>
        {mayCheck && (
          <EmptyContent>
            <Button variant="outline" nativeButton={false} render={<Link to="/checks/new" viewTransition />}>
              {t('newCheck.title')}
            </Button>
          </EmptyContent>
        )}
      </Empty>
    )
  }
  return (
    <ul className="divide-y">
      {recent.map((item) => (
        <li key={item.id} className="flex flex-wrap items-center justify-between gap-x-4 gap-y-2 py-3 first:pt-0 last:pb-0">
          <div className="min-w-0">
            <Link to={`/checks/${item.id}`} viewTransition className="font-medium hover:underline">
              {item.company_name || item.vat_number || `FN ${item.company_register_number}`}
            </Link>
            <p className="text-sm text-muted-foreground">
              <time dateTime={item.started_at}>{format.dateTime(item.started_at)}</time>
            </p>
          </div>
          {item.overall_level && item.overall_summary ? (
            <OverallBadge overall={{ level: item.overall_level, summary: item.overall_summary }} runId={item.id} />
          ) : (
            <span className="text-sm text-muted-foreground">{t('history.running')}</span>
          )}
        </li>
      ))}
    </ul>
  )
}

type StatCardProps = { label: string; value: Loaded<number>; hint?: string; to?: string; link?: string }

function StatCard({ label, value, hint, to, link }: StatCardProps) {
  return (
    <Card size="sm">
      <CardHeader>
        <CardDescription>{label}</CardDescription>
      </CardHeader>
      <CardContent>
        {value === null ? (
          <Skeleton className="h-8 w-10" />
        ) : (
          <p className="font-heading text-2xl font-semibold tabular-nums">{value === 'error' ? '–' : value}</p>
        )}
      </CardContent>
      <CardFooter>
        {to ? (
          <Button variant="link" size="sm" className="px-0" nativeButton={false} render={<Link to={to} viewTransition />}>
            {link}
            <ArrowRightIcon data-icon="inline-end" />
          </Button>
        ) : (
          <span className="text-sm text-muted-foreground">{hint}</span>
        )}
      </CardFooter>
    </Card>
  )
}
