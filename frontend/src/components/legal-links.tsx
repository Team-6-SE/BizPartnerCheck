import { Link, useInRouterContext } from 'react-router'
import { useTranslation } from 'react-i18next'

import { LEGAL_PAGES, LEGAL_PATHS } from '@/legal/operator'
import { cn } from '@/lib/utils'

/** S9.4: imprint, privacy notice and terms, in the footer of every page. */
export function LegalLinks({ className }: { className?: string }) {
  const { t } = useTranslation()
  // The sign-in state screens (App.tsx) show this before the router exists: plain links there.
  const inRouter = useInRouterContext()
  const linkClass =
    'underline-offset-4 hover:text-foreground hover:underline focus-visible:text-foreground focus-visible:underline'
  return (
    <nav aria-label={t('legal.links.label')} className={cn('text-sm text-muted-foreground', className)}>
      <ul className="flex flex-wrap items-center justify-center gap-x-4 gap-y-1">
        {LEGAL_PAGES.map((page) => (
          <li key={page}>
            {inRouter ? (
              <Link to={LEGAL_PATHS[page]} viewTransition className={linkClass}>
                {t(`legal.links.${page}`)}
              </Link>
            ) : (
              <a href={LEGAL_PATHS[page]} className={linkClass}>
                {t(`legal.links.${page}`)}
              </a>
            )}
          </li>
        ))}
      </ul>
    </nav>
  )
}
