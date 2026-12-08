import { ArrowLeftIcon } from 'lucide-react'
import { useEffect } from 'react'
import { useTranslation } from 'react-i18next'
import { Link } from 'react-router'

import { LegalLinks } from '@/components/legal-links'
import { Button } from '@/components/ui/button'
import { currentLanguage, LANGUAGES, setLanguage } from '@/i18n'
import { useFormat } from '@/i18n/format'
import { LEGAL_CONTACT_EMAIL, LEGAL_TEXTS_UPDATED, type LegalPageKind } from '@/legal/operator'

type Section = {
  title: string
  text?: Record<string, string>
  list?: Record<string, string>
}

/**
 * S9.4: imprint, privacy notice or terms of use. Public, so it can be read before signing in,
 * from the landing page, the app and Keycloak's sign-in pages.
 */
export function LegalPage({ page }: { page: LegalPageKind }) {
  const { t, i18n } = useTranslation()
  const format = useFormat()
  const language = currentLanguage(i18n.resolvedLanguage)

  // A legal page opened from a link starts at the top, not where the last page was scrolled to.
  // Braces: newer browsers return a Promise from scrollTo, which React would take as a cleanup.
  useEffect(() => {
    window.scrollTo(0, 0)
  }, [page])

  const values = {
    operator: t('legal.operator.name'),
    institution: t('legal.operator.institution'),
    address: t('legal.operator.address'),
    email: LEGAL_CONTACT_EMAIL,
    // The same text as on the result screen, in the PDF and in the API docs (T9.4.3).
    disclaimer: t('overall.disclaimer'),
  }
  const sections = t(`legal.${page}.sections`, { returnObjects: true, ...values }) as Record<string, Section>
  const title = t(`legal.${page}.title`)

  return (
    <div className="flex min-h-svh flex-col bg-background">
      <title>{`${title} · BizPartnerCheck`}</title>
      <header className="border-b">
        <div className="mx-auto flex h-14 w-full max-w-3xl items-center justify-between gap-4 px-4 sm:px-8">
          <Link to="/" viewTransition className="flex items-center gap-2" aria-label={t('legal.page.home')}>
            <img src="/favicon.svg" alt="" width={24} height={24} className="size-6" />
            <span className="font-heading font-semibold tracking-tight">BizPartnerCheck</span>
          </Link>
          <div role="group" aria-label={t('common.language')} className="flex gap-1">
            {LANGUAGES.map((option) => (
              <Button
                key={option}
                size="sm"
                variant={option === language ? 'secondary' : 'ghost'}
                lang={option}
                aria-pressed={option === language}
                onClick={() => void setLanguage(option)}
              >
                <span aria-hidden="true">{option.toUpperCase()}</span>
                <span className="sr-only">{t(`common.languages.${option}`)}</span>
              </Button>
            ))}
          </div>
        </div>
      </header>

      <main id="main" className="mx-auto w-full max-w-3xl flex-1 px-4 py-10 sm:px-8">
        <Button variant="ghost" size="sm" className="-ml-2 mb-6" nativeButton={false} render={<Link to="/" viewTransition />}>
          <ArrowLeftIcon data-icon="inline-start" />
          {t('legal.page.back')}
        </Button>
        <article className="space-y-8">
          <header className="space-y-2">
            <h1 className="font-heading text-3xl font-semibold tracking-tight text-balance">{title}</h1>
            <p className="text-sm text-muted-foreground">
              {t('legal.page.updated', { date: format.date(LEGAL_TEXTS_UPDATED) })}
            </p>
            <p className="text-pretty text-muted-foreground">{t(`legal.${page}.intro`)}</p>
          </header>
          {Object.entries(sections).map(([key, section]) => (
            <section key={key} aria-labelledby={`legal-${key}`} className="space-y-3">
              <h2 id={`legal-${key}`} className="font-heading text-lg font-semibold">
                {section.title}
              </h2>
              {section.list && (
                <ul className="list-disc space-y-1.5 pl-5 text-pretty">
                  {Object.entries(section.list).map(([item, text]) => (
                    <li key={item}>{text}</li>
                  ))}
                </ul>
              )}
              {section.text &&
                Object.entries(section.text).map(([paragraph, text]) => (
                  <p key={paragraph} className="text-pretty">
                    {text}
                  </p>
                ))}
            </section>
          ))}
        </article>
      </main>

      <footer className="border-t py-6">
        <LegalLinks />
      </footer>
    </div>
  )
}
