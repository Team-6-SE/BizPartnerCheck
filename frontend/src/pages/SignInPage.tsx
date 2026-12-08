import { useState } from 'react'
import { ArrowRightIcon, LogInIcon } from 'lucide-react'
import { useAuth } from 'react-oidc-context'
import { Link, useSearchParams } from 'react-router'

import { IDLE_TIMEOUT_MINUTES, signIn } from '@/auth/oidc'
import { FullPageMessage } from '@/components/full-page-message'
import { Button } from '@/components/ui/button'
import { useTranslation } from 'react-i18next'

/** Public page: after signing out, after inactivity, or when opened directly. */
export function SignInPage() {
  const auth = useAuth()
  const [params] = useSearchParams()
  const [unreachable, setUnreachable] = useState(false)
  const { t } = useTranslation()

  if (auth.isAuthenticated) {
    return (
      <FullPageMessage title={t('signIn.signedInTitle')} description={auth.user?.profile.email}>
        <Button className="w-full" nativeButton={false} render={<Link to="/" viewTransition />}>
          {t('signIn.goToApp')}
          <ArrowRightIcon data-icon="inline-end" />
        </Button>
      </FullPageMessage>
    )
  }

  const description =
    params.get('reason') === 'idle'
      ? t('signIn.idle', { minutes: IDLE_TIMEOUT_MINUTES })
      : params.has('signed_out')
        ? t('signIn.signedOut')
        : t('signIn.intro')

  return (
    <FullPageMessage title={t('signIn.title')} description={description}>
      <Button
        className="w-full"
        onClick={() => {
          setUnreachable(false)
          signIn('/').catch(() => setUnreachable(true))
        }}
        disabled={Boolean(auth.activeNavigator)}
      >
        <LogInIcon data-icon="inline-start" />
        {t('signIn.signIn')}
      </Button>
      {unreachable && (
        <p role="alert" className="text-center text-sm text-destructive">
          {t('signIn.unreachable')}
        </p>
      )}
      <p className="text-center text-sm text-muted-foreground">
        {t('signIn.newHere')}{' '}
        <Link to="/register" viewTransition className="text-foreground underline underline-offset-4 hover:text-primary">
          {t('signIn.register')}
        </Link>
      </p>
    </FullPageMessage>
  )
}
