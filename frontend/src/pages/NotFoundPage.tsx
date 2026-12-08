import { CompassIcon } from 'lucide-react'
import { Link } from 'react-router'

import { ComingSoon } from '@/components/coming-soon'
import { PageHeader } from '@/components/page-header'
import { Button } from '@/components/ui/button'
import { useTranslation } from 'react-i18next'

export function NotFoundPage() {
  const { t } = useTranslation()
  return (
    <div className="flex flex-col gap-6">
      <PageHeader title={t('notFound.title')} description={t('notFound.description')} />
      <ComingSoon icon={CompassIcon} title={t('notFound.emptyTitle')} description={t('notFound.emptyDescription')}>
        <Button variant="outline" nativeButton={false} render={<Link to="/" viewTransition />}>
          {t('notFound.goToDashboard')}
        </Button>
      </ComingSoon>
    </div>
  )
}
