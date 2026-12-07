import { useEffect, useState } from 'react'
import { ArrowRightIcon, HistoryIcon, SearchCheckIcon } from 'lucide-react'
import { Link } from 'react-router'

import { listPartners } from '@/api/partners'
import { ComingSoon } from '@/components/coming-soon'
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
import { Skeleton } from '@/components/ui/skeleton'
import { useTranslation } from 'react-i18next'

export function DashboardPage() {
  // The partner count is real; everything about checks comes later.
  const [partnerCount, setPartnerCount] = useState<number | null | 'error'>(null)
  const { t } = useTranslation()

  useEffect(() => {
    let cancelled = false
    listPartners()
     .then((result) => !cancelled && setPartnerCount(result.total))
      .catch(() => !cancelled && setPartnerCount('error'))
    return () => {
      cancelled = true
    }
  }, [])

  return (
    <div className="flex flex-col gap-6">
      <PageHeader
        title={t('dashboard.title')}
        description={t('dashboard.description')}
        actions={
          <Button nativeButton={false} render={<Link to="/checks/new" viewTransition />}>
            <SearchCheckIcon data-icon="inline-start" />
            {t('newCheck.title')}
          </Button>
        }
      />

      <div className="grid gap-4 sm:grid-cols-3">
        <Card size="sm">
          <CardHeader>
            <CardDescription>{t('partners.title')}</CardDescription>
          </CardHeader>
          <CardContent>
            {partnerCount === null ? (
              <Skeleton className="h-8 w-10" />
            ) : (
              <p className="font-heading text-2xl font-semibold tabular-nums">
                {partnerCount === 'error' ? '–' : partnerCount}
              </p>
            )}
          </CardContent>
          <CardFooter>
            <Button variant="link" size="sm" className="px-0" nativeButton={false} render={<Link to="/partners" viewTransition />}>
              {t('dashboard.managePartners')}
              <ArrowRightIcon data-icon="inline-end" />
            </Button>
          </CardFooter>
        </Card>
        <StatCard label={t('dashboard.checksThisMonth')} />
        <StatCard label={t('dashboard.needsAttention')} />
      </div>

      <Card>
        <CardHeader>
          <CardTitle>
            <h2>{t('dashboard.recent')}</h2>
          </CardTitle>
          <CardDescription>{t('dashboard.recentHint')}</CardDescription>
        </CardHeader>
        <CardContent>
          <ComingSoon
            icon={HistoryIcon}
            title={t('dashboard.noChecks')}
            description={t('dashboard.noChecksHint')}
          />
        </CardContent>
      </Card>
    </div>
  )
}

function StatCard({ label }: { label: string }) {
  const { t } = useTranslation()
  return (
    <Card size="sm">
      <CardHeader>
        <CardDescription>{label}</CardDescription>
      </CardHeader>
      <CardContent>
        <p className="font-heading text-2xl font-semibold text-muted-foreground">–</p>
      </CardContent>
      <CardFooter>
        <span className="text-sm text-muted-foreground">{t('common.comingSoon')}</span>
      </CardFooter>
    </Card>
  )
}
