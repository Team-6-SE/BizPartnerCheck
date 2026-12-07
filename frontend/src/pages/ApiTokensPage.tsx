import { useCallback, useEffect, useState, type FormEvent } from 'react'
import { CopyIcon, KeyRoundIcon, PlusIcon, RefreshCwIcon } from 'lucide-react'

import {
  createApiToken, listApiTokens, revokeApiToken,
  type ApiToken, type CreatedApiToken, type TokenScope,
} from '@/api/tokens'
import { useRoles } from '@/auth/roles'
import { PageHeader } from '@/components/page-header'
import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { Input } from '@/components/ui/input'
import { NativeSelect, NativeSelectOption } from '@/components/ui/native-select'
import { useTranslation } from 'react-i18next'
import i18n from '@/i18n'
import { useFormat, type Formatters } from '@/i18n/format'

const scopes: TokenScope[] = ['checker', 'reviewer']
const lifetimes = [30, 90, 180, 365]

function errorMessage(error: unknown) {
  return error instanceof Error ? error.message : i18n.t('common.somethingWrong')
}

function formatDate(value: string | null, format: Formatters) {
  return value ? format.dateTime(value) : i18n.t('tokens.never')
}

export function ApiTokensPage() {
  const isOrgAdmin = useRoles().has('org-admin')
  const { t } = useTranslation()

  const [tokens, setTokens] = useState<ApiToken[]>([])
  const [name, setName] = useState('')
  const [scope, setScope] = useState<TokenScope>('checker')
  const [lifetime, setLifetime] = useState(90)
  const [created, setCreated] = useState<CreatedApiToken | null>(null)
  const [busy, setBusy] = useState(false)
  const [loading, setLoading] = useState(true)
  const [message, setMessage] = useState('')
  const [error, setError] = useState('')

  const load = useCallback(async () => {
    try {
      setError('')
      setTokens(await listApiTokens())
    } catch (reason) {
      setError(errorMessage(reason))
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => {
    if (isOrgAdmin) void load()
    else setLoading(false)
  }, [isOrgAdmin, load])

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    setBusy(true)
    setError('')
    setMessage('')
    try {
      const token = await createApiToken(name.trim(), scope, lifetime)
      setCreated(token)
      setName('')
      await load()
    } catch (reason) {
      setError(errorMessage(reason))
    } finally {
      setBusy(false)
    }
  }

  async function revoke(token: ApiToken) {
    if (!window.confirm(t('tokens.confirmRevoke', { name: token.name }))) return
    setBusy(true)
    setError('')
    setMessage('')
    try {
      await revokeApiToken(token.id)
      if (created?.id === token.id) setCreated(null)
      setMessage(t('tokens.revoked', { name: token.name }))
      await load()
    } catch (reason) {
      setError(errorMessage(reason))
    } finally {
      setBusy(false)
    }
  }

  return (
    <div className="flex flex-col gap-6">
      <PageHeader
        title={t('tokens.title')}
        description={t('tokens.description')}
        actions={isOrgAdmin ? <Button variant="outline" disabled={busy} onClick={() => void load()}>
          <RefreshCwIcon data-icon="inline-start" /> {t('users.refresh')}
        </Button> : undefined}
      />
      {!isOrgAdmin ? <Card><CardContent className="py-6">
        {t('tokens.adminsOnly')}
      </CardContent></Card> : <>
        <Card>
          <CardHeader>
            <CardTitle><h2>{t('tokens.createTitle')}</h2></CardTitle>
            <CardDescription>{t('tokens.createHint')}</CardDescription>
          </CardHeader>
          <CardContent>
            <form onSubmit={(event) => void submit(event)} className="grid gap-3 md:grid-cols-4">
              <label className="grid gap-1 text-sm">{t('tokens.name')}
                <Input value={name} onChange={(e) => setName(e.target.value)} required maxLength={100} placeholder={t('tokens.namePlaceholder')} />
              </label>
              <label className="grid gap-1 text-sm">{t('tokens.access')}
                <NativeSelect value={scope} onChange={(e) => setScope(e.target.value as TokenScope)}>
                  {scopes.map((value) =>
                    <NativeSelectOption key={value} value={value}>{t(`tokens.scopes.${value}`)}</NativeSelectOption>)}
                </NativeSelect>
              </label>
              <label className="grid gap-1 text-sm">{t('tokens.validFor')}
                <NativeSelect value={String(lifetime)} onChange={(e) => setLifetime(Number(e.target.value))}>
                  {lifetimes.map((days) => <NativeSelectOption key={days} value={String(days)}>{t('tokens.days', { count: days })}</NativeSelectOption>)}
                </NativeSelect>
              </label>
              <div className="flex items-end"><Button disabled={busy || !name.trim()} type="submit">
                <PlusIcon data-icon="inline-start" /> {t('tokens.create')}
              </Button></div>
            </form>
          </CardContent>
        </Card>

        {created && <NewTokenSecret token={created} onDone={() => setCreated(null)} />}
        {error && <div role="alert" className="rounded border border-red-300 p-3 text-sm text-red-700">{error}</div>}
        {message && <div role="status" className="rounded border p-3 text-sm">{message}</div>}

        <Card>
          <CardHeader>
            <CardTitle><h2>{t('tokens.list')}</h2></CardTitle>
            <CardDescription>{t('tokens.listHint')}</CardDescription>
          </CardHeader>
          <CardContent className="grid gap-3">
            {loading ? <p>{t('tokens.loading')}</p> : tokens.length === 0 ? (
              <div className="flex flex-col items-center gap-2 py-8 text-center text-sm text-muted-foreground">
                <KeyRoundIcon aria-hidden />
                <p>{t('tokens.none')}</p>
              </div>
            ) : tokens.map((token) => <TokenRow key={token.id} token={token} busy={busy} onRevoke={revoke} />)}
          </CardContent>
        </Card>
      </>}
    </div>
  )
}

function TokenRow({ token, busy, onRevoke }: {
  token: ApiToken
  busy: boolean
  onRevoke: (token: ApiToken) => Promise<void>
}) {
  const { t } = useTranslation()
  const format = useFormat()
  return <div className="grid gap-3 rounded-lg border p-4 lg:grid-cols-[minmax(180px,1fr)_minmax(260px,2fr)_auto] lg:items-center">
    <div className="min-w-0">
      <div className="flex flex-wrap items-center gap-2">
        <span className="font-medium">{token.name}</span>
        <Badge variant={token.status === 'active' ? 'default' : 'secondary'}>{t(`tokens.statuses.${token.status}`)}</Badge>
      </div>
      <div className="text-sm text-muted-foreground">{t(`tokens.scopes.${token.scope}`)}</div>
      <div className="truncate font-mono text-xs text-muted-foreground">{token.client_id}</div>
    </div>
    <dl className="grid grid-cols-[auto_1fr] gap-x-3 gap-y-1 text-sm">
      <dt className="text-muted-foreground">{t('tokens.created')}</dt>
      <dd>{formatDate(token.created_at, format)}{token.created_by ? ` ${t('tokens.by', { name: token.created_by })}` : ''}</dd>
      <dt className="text-muted-foreground">{t('tokens.expires')}</dt>
      <dd>{formatDate(token.expires_at, format)}</dd>
      <dt className="text-muted-foreground">{t('tokens.lastUsed')}</dt>
      <dd>{formatDate(token.last_used_at, format)}</dd>
      {token.revoked_at && <><dt className="text-muted-foreground">{t('tokens.revokedAt')}</dt><dd>{formatDate(token.revoked_at, format)}</dd></>}
    </dl>
    <div>
      {token.status !== 'revoked' && <Button size="sm" variant="outline" disabled={busy} onClick={() => void onRevoke(token)}>
        {t('tokens.revoke')}
      </Button>}
    </div>
  </div>
}

function NewTokenSecret({ token, onDone }: { token: CreatedApiToken, onDone: () => void }) {
  const { t } = useTranslation()
  const [copied, setCopied] = useState('')

  async function copy(label: string, value: string) {
    try {
      await navigator.clipboard.writeText(value)
      setCopied(label)
    } catch {
      setCopied('')
    }
  }

  const example = `curl -s -X POST "${token.token_url}" \\
  -d grant_type=client_credentials \\
  -d client_id=${token.client_id} \\
  -d client_secret=<secret>`

  return <Card className="border-amber-400">
    <CardHeader>
      <CardTitle><h2>{t('tokens.secretTitle')}</h2></CardTitle>
      <CardDescription>
        {t('tokens.secretHint', { name: token.name })}
      </CardDescription>
    </CardHeader>
    <CardContent className="grid gap-3 text-sm">
      {([[t('tokens.clientId'), token.client_id], [t('tokens.clientSecret'), token.client_secret], [t('tokens.tokenUrl'), token.token_url]] as const).map(([label, value]) =>
        <div key={label} className="grid gap-1">
          <span className="text-muted-foreground">{label}</span>
          <div className="flex gap-2">
            <Input readOnly value={value} className="font-mono" aria-label={label} onFocus={(e) => e.currentTarget.select()} />
            <Button type="button" variant="outline" onClick={() => void copy(label, value)} aria-label={t('tokens.copyLabel', { label })}>
              <CopyIcon data-icon="inline-start" /> {copied === label ? t('tokens.copied') : t('tokens.copy')}
            </Button>
          </div>
        </div>)}
      <div className="grid gap-1">
        <span className="text-muted-foreground">{t('tokens.usage')}</span>
        <pre className="overflow-x-auto rounded bg-muted p-3 text-xs">{example}</pre>
      </div>
      <div><Button onClick={onDone}>{t('tokens.stored')}</Button></div>
    </CardContent>
  </Card>
}
