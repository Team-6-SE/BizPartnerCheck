import { useCallback, useEffect, useState } from 'react'
import { listPlatformOrganizations, changePlatformOrganizationStatus, deletePlatformOrganization, type PlatformOrganization } from '@/api/organizations'
import { useRoles } from '@/auth/roles'
import { PageHeader } from '@/components/page-header'
import { Alert, AlertDescription } from '@/components/ui/alert'
import { Button } from '@/components/ui/button'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'

function errorMessage(error: unknown): string {
  return error instanceof Error ? error.message : 'Something went wrong.'
}

export function OrganizationsPage() {
  const allowed = useRoles().has('platform-admin')
  const [organizations, setOrganizations] = useState<PlatformOrganization[]>([])
  const [loading, setLoading] = useState(true)
  const [busy, setBusy] = useState<string | null>(null)
  const [error, setError] = useState('')
  const [message, setMessage] = useState('')

  const load = useCallback(async () => {
    try {
      setOrganizations(await listPlatformOrganizations())
    } catch (reason) {
      setError(errorMessage(reason))
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => {
    if (!allowed) return
    let active = true
    listPlatformOrganizations()
      .then((items) => {
        if (active) setOrganizations(items)
      })
      .catch((reason: unknown) => {
        if (active) setError(errorMessage(reason))
      })
      .finally(() => {
        if (active) setLoading(false)
      })
    return () => {
      active = false
    }
  }, [allowed])

  async function remove(org: PlatformOrganization) {
    if (org.status !== 'suspended' || org.user_count !== 0) return
    const name = window.prompt(`Permanently delete ${org.name}? Type the exact name:`)
    if (name === null) return
    if (name !== org.name) { setError('Name mismatch.'); return }
    setBusy(org.id)
    setError('')
    setMessage('')
    try {
      await deletePlatformOrganization(org.id, name)
      await load()
      setMessage(`${org.name} deleted.`)
    } catch (reason) {
      setError(errorMessage(reason))
    } finally { setBusy(null) }
  }

  async function toggle(org: PlatformOrganization) {
    const suspended = org.status !== 'suspended'
    if (!window.confirm(`${suspended ? 'Suspend' : 'Reactivate'} ${org.name}?`)) return
    setBusy(org.id)
    setMessage('')
    setError('')
    try {
      await changePlatformOrganizationStatus(org.id, suspended)
      await load()
      setMessage(`${org.name} ${suspended ? 'suspended' : 'reactivated'}.`)
    } catch (reason) {
      setError(errorMessage(reason))
    } finally {
      setBusy(null)
    }
  }

  return (
    <div className="flex flex-col gap-6">
      <PageHeader
        title="Organizations"
        description="Manage customer subscriptions. Only platform administrators can access this page."
        actions={allowed ? <Button variant="outline" disabled={busy !== null} onClick={() => { setError(''); void load() }}>Refresh</Button> : undefined}
      />
      {!allowed ? <Card><CardContent className="py-6">Only platform administrators can manage organizations.</CardContent></Card> : <>
        {error && <Alert variant="destructive"><AlertDescription>{error}</AlertDescription></Alert>}
        {message && <Alert role="status"><AlertDescription>{message}</AlertDescription></Alert>}
        <Card>
          <CardHeader>
            <CardTitle>All Organizations</CardTitle>
            <CardDescription>Suspended customers can still sign in and read their data, but cannot start checks. Permanent deletion requires suspension, no remaining users, and typed confirmation.</CardDescription>
          </CardHeader>
          <CardContent className="grid gap-3">
            {loading ? <p>Loading organizations…</p> : organizations.length === 0 ? <p>No organizations found.</p> : organizations.map((org) => (
              <div key={org.id} className="grid gap-3 rounded-lg border p-4 md:grid-cols-[minmax(160px,1fr)_auto] md:items-center">
                <div className="min-w-0">
                  <div className="font-medium">{org.name}</div>
                  <div className="text-sm text-muted-foreground">Created {new Date(org.created_at).toLocaleDateString()} · Users: {org.user_count} · Checks: {org.check_count}</div>
                  <div className="text-xs text-muted-foreground">Status: {org.status}</div>
                </div>
                <div className="flex flex-wrap gap-2">
                <Button variant="outline" disabled={busy !== null} onClick={() => void toggle(org)}>
                  {org.status === 'suspended' ? 'Reactivate' : 'Suspend'}
                </Button>
                  <Button variant="destructive"
                    disabled={busy !== null || org.status !== 'suspended' || org.user_count !== 0}
                    onClick={() => void remove(org)}>Delete</Button>
                </div>
              </div>
            ))}
          </CardContent>
        </Card>
      </>}
    </div>
  )
}
