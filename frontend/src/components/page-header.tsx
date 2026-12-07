import type { ReactNode } from 'react'

import { Badge } from '@/components/ui/badge'
import { useTranslation } from 'react-i18next'

type PageHeaderProps = {
  title: string
  description: string
  /** Shows a "Coming Soon" badge for screens that are not built yet. */
  comingSoon?: boolean
  actions?: ReactNode
}

export function PageHeader({ title, description, comingSoon, actions }: PageHeaderProps) {
  const { t } = useTranslation()
  return (
    // Wraps instead of squeezing: longer (e.g. German) buttons move below the title.
    <header className="flex flex-wrap items-start justify-between gap-4">
      <title>{`${title} · BizPartnerCheck`}</title>
      <div className="flex min-w-0 flex-1 basis-72 flex-col gap-1">
        <div className="flex flex-wrap items-center gap-2">
          <h1 className="font-heading text-2xl font-semibold tracking-tight text-balance">{title}</h1>
          {comingSoon && <Badge variant="secondary">{t('common.comingSoon')}</Badge>}
        </div>
        <p className="text-muted-foreground text-pretty">{description}</p>
      </div>
      {actions && <div className="flex flex-wrap items-center gap-2">{actions}</div>}
    </header>
  )
}
