import { useCallback, useEffect, useState, type FormEvent } from 'react'
import { CopyIcon, KeyRoundIcon, PlusIcon, RefreshCwIcon } from 'lucide-react'

import {
  createApiToken, listApiTokens, revokeApiToken,
  type ApiToken, type CreatedApiToken, type TokenScope, type TokenStatus,
} from '@/api/tokens'
import { useRoles } from '@/auth/roles'
import { PageHeader } from '@/components/page-header'
import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { Input } from '@/components/ui/input'
import { NativeSelect, NativeSelectOption } from '@/components/ui/native-select'

const scopeNames: Record<TokenScope, string> = {
  checker: 'Run checks and read results',
  reviewer: 'Read only',
}
const statusNames: Record<TokenStatus, string> = {
  active: 'Active', expired: 'Expired', revoked: 'Revoked',
}
const lifetimes = [30, 90, 180, 365]

function errorMessage(error: unknown) {
  return error instanceof Error ? error.message : 'Something went wrong.'
}

function formatDate(value: string | null) {
  return value ? new Date(value).toLocaleString() : 'Never'
}

export function ApiTokensPage() {
  const isOrgAdmin = useRoles().has('org-admin')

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
    if (!window.confirm(`Revoke "${token.name}"? Software using it stops working at once. This cannot be undone.`)) return
    setBusy(true)
    setError('')
    setMessage('')
    try {
      await revokeApiToken(token.id)
      if (created?.id === token.id) setCreated(null)
      setMessage(`"${token.name}" was revoked.`)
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
        title="API Tokens"
        description="Let your ERP or accounting software run checks through the REST API."
        actions={isOrgAdmin ? <Button variant="outline" disabled={busy} onClick={() => void load()}>
          <RefreshCwIcon data-icon="inline-start" /> Refresh
        </Button> : undefined}
      />
      {!isOrgAdmin ? <Card><CardContent className="py-6">
        Only organisation admins can manage API tokens.
      </CardContent></Card> : <>
        <Card>
          <CardHeader>
            <CardTitle><h2>Create token</h2></CardTitle>
            <CardDescription>Give the token a name you will recognise later, e.g. the name of the software.</CardDescription>
          </CardHeader>
          <CardContent>
            <form onSubmit={(event) => void submit(event)} className="grid gap-3 md:grid-cols-4">
              <label className="grid gap-1 text-sm">Name
                <Input value={name} onChange={(e) => setName(e.target.value)} required maxLength={100} placeholder="e.g. SAP Business One" />
              </label>
              <label className="grid gap-1 text-sm">Access
                <NativeSelect value={scope} onChange={(e) => setScope(e.target.value as TokenScope)}>
                  {(Object.keys(scopeNames) as TokenScope[]).map((value) =>
                    <NativeSelectOption key={value} value={value}>{scopeNames[value]}</NativeSelectOption>)}
                </NativeSelect>
              </label>
              <label className="grid gap-1 text-sm">Valid for
                <NativeSelect value={String(lifetime)} onChange={(e) => setLifetime(Number(e.target.value))}>
                  {lifetimes.map((days) => <NativeSelectOption key={days} value={String(days)}>{days} days</NativeSelectOption>)}
                </NativeSelect>
              </label>
              <div className="flex items-end"><Button disabled={busy || !name.trim()} type="submit">
                <PlusIcon data-icon="inline-start" /> Create token
              </Button></div>
            </form>
          </CardContent>
        </Card>

        {created && <NewTokenSecret token={created} onDone={() => setCreated(null)} />}
        {error && <div role="alert" className="rounded border border-red-300 p-3 text-sm text-red-700">{error}</div>}
        {message && <div role="status" className="rounded border p-3 text-sm">{message}</div>}

        <Card>
          <CardHeader>
            <CardTitle><h2>Tokens</h2></CardTitle>
            <CardDescription>A revoked token is refused at once. Expired and revoked tokens stay listed for your records.</CardDescription>
          </CardHeader>
          <CardContent className="grid gap-3">
            {loading ? <p>Loading tokens…</p> : tokens.length === 0 ? (
              <div className="flex flex-col items-center gap-2 py-8 text-center text-sm text-muted-foreground">
                <KeyRoundIcon aria-hidden />
                <p>No API tokens yet.</p>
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
  return <div className="grid gap-3 rounded-lg border p-4 lg:grid-cols-[minmax(180px,1fr)_minmax(260px,2fr)_auto] lg:items-center">
    <div className="min-w-0">
      <div className="flex flex-wrap items-center gap-2">
        <span className="font-medium">{token.name}</span>
        <Badge variant={token.status === 'active' ? 'default' : 'secondary'}>{statusNames[token.status]}</Badge>
      </div>
      <div className="text-sm text-muted-foreground">{scopeNames[token.scope]}</div>
      <div className="truncate font-mono text-xs text-muted-foreground">{token.client_id}</div>
    </div>
    <dl className="grid grid-cols-[auto_1fr] gap-x-3 gap-y-1 text-sm">
      <dt className="text-muted-foreground">Created</dt>
      <dd>{formatDate(token.created_at)}{token.created_by ? ` by ${token.created_by}` : ''}</dd>
      <dt className="text-muted-foreground">Expires</dt>
      <dd>{formatDate(token.expires_at)}</dd>
      <dt className="text-muted-foreground">Last used</dt>
      <dd>{formatDate(token.last_used_at)}</dd>
      {token.revoked_at && <><dt className="text-muted-foreground">Revoked</dt><dd>{formatDate(token.revoked_at)}</dd></>}
    </dl>
    <div>
      {token.status !== 'revoked' && <Button size="sm" variant="outline" disabled={busy} onClick={() => void onRevoke(token)}>
        Revoke
      </Button>}
    </div>
  </div>
}

function NewTokenSecret({ token, onDone }: { token: CreatedApiToken, onDone: () => void }) {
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
      <CardTitle><h2>Copy the secret now</h2></CardTitle>
      <CardDescription>
        This is the only time the secret of "{token.name}" is shown. Store it in your software's settings.
        If it is lost, revoke the token and create a new one.
      </CardDescription>
    </CardHeader>
    <CardContent className="grid gap-3 text-sm">
      {([['Client ID', token.client_id], ['Client secret', token.client_secret], ['Token URL', token.token_url]] as const).map(([label, value]) =>
        <div key={label} className="grid gap-1">
          <span className="text-muted-foreground">{label}</span>
          <div className="flex gap-2">
            <Input readOnly value={value} className="font-mono" aria-label={label} onFocus={(e) => e.currentTarget.select()} />
            <Button type="button" variant="outline" onClick={() => void copy(label, value)} aria-label={`Copy ${label}`}>
              <CopyIcon data-icon="inline-start" /> {copied === label ? 'Copied' : 'Copy'}
            </Button>
          </div>
        </div>)}
      <div className="grid gap-1">
        <span className="text-muted-foreground">Get an access token (valid 5 minutes), then call the API with "Authorization: Bearer &lt;access token&gt;":</span>
        <pre className="overflow-x-auto rounded bg-muted p-3 text-xs">{example}</pre>
      </div>
      <div><Button onClick={onDone}>I have stored the secret</Button></div>
    </CardContent>
  </Card>
}
