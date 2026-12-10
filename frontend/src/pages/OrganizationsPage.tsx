import { useCallback, useEffect, useState } from 'react'
import { listPlatformOrganizations, changePlatformOrganizationStatus, deletePlatformOrganization, type PlatformOrganization } from '@/api/organizations'
import { useRoles } from '@/auth/roles'
import { PageHeader } from '@/components/page-header'
import { Alert, AlertDescription } from '@/components/ui/alert'
import { Button } from '@/components/ui/button'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { useTranslation } from 'react-i18next'
import i18n from '@/i18n'
import { useFormat } from '@/i18n/format'
import { getSourceHealth, type MonitoringResponse } from '@/api/monitoring'

function errorMessage(error: unknown): string {
  return error instanceof Error ? error.message : i18n.t('common.somethingWrong')
}

export function OrganizationsPage() {
  const allowed = useRoles().has('platform-admin')
  const { t } = useTranslation()
  const format = useFormat()
  const [organizations, setOrganizations] = useState<PlatformOrganization[]>([])
  const [monitoring, setMonitoring] = useState<MonitoringResponse | null>(null)
  const [monitoringError, setMonitoringError] = useState('')
  const isGerman = i18n.language.startsWith('de')
  const refreshMonitoring = useCallback(async () => {
    try {
      setMonitoring(await getSourceHealth())
      setMonitoringError('')
    } catch (reason) { setMonitoringError(errorMessage(reason)) }
  }, [])
  useEffect(() => { if (allowed) void refreshMonitoring() }, [allowed, refreshMonitoring])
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
    const name = window.prompt(t('organizations.confirmDelete', { name: org.name }))
    if (name === null) return
    if (name !== org.name) { setError(t('organizations.nameMismatch')); return }
    setBusy(org.id)
    setError('')
    setMessage('')
    try {
      await deletePlatformOrganization(org.id, name)
      await load()
      setMessage(t('organizations.deleted', { name: org.name }))
    } catch (reason) {
      setError(errorMessage(reason))
    } finally { setBusy(null) }
  }

  async function toggle(org: PlatformOrganization) {
    const suspended = org.status !== 'suspended'
    if (!window.confirm(t(suspended ? 'organizations.confirmSuspend' : 'organizations.confirmReactivate', { name: org.name }))) return
    setBusy(org.id)
    setMessage('')
    setError('')
    try {
      await changePlatformOrganizationStatus(org.id, suspended)
      await load()
      setMessage(t(suspended ? 'organizations.suspended' : 'organizations.reactivated', { name: org.name }))
    } catch (reason) {
      setError(errorMessage(reason))
    } finally {
      setBusy(null)
    }
  }
   const sourceAlertText = isGerman ? 'Warnung: Datenquelle prüfen' : 'Warning: source requires attention'
  return (
    <div className="flex flex-col gap-6">
      <PageHeader
        title={t('organizations.title')}
        description={t('organizations.description')}
        actions={allowed ? <Button variant="outline" disabled={busy !== null} onClick={() => { setError(''); void load() }}>{t('users.refresh')}</Button> : undefined}
      />
      {!allowed ? <Card><CardContent className="py-6">{t('organizations.adminsOnly')}</CardContent></Card> : <>
        {error && <Alert variant="destructive"><AlertDescription>{error}</AlertDescription></Alert>}
        {message && <Alert role="status"><AlertDescription>{message}</AlertDescription></Alert>}
        <Card>
          <CardHeader>
            <CardTitle>{isGerman ? 'Datenquellen-Status' : 'Data source health'}</CardTitle>
            <CardDescription>{isGerman ? 'Letzte Prüfungen und Datenalter' : 'Recent checks and data freshness'}</CardDescription>
          </CardHeader>
          <CardContent className="grid gap-3">
            <Button variant="outline" className="w-fit" onClick={() => void refreshMonitoring()}>{isGerman ? 'Status aktualisieren' : 'Refresh status'}</Button>
            {monitoringError && <Alert variant="destructive"><AlertDescription>{monitoringError}</AlertDescription></Alert>}
            {!monitoring && !monitoringError && <p>{isGerman ? 'Laden...' : 'Loading...'}</p>}
            {monitoring?.sources.map((source) => (
              <div key={source.source} className="rounded-lg border p-3">
                <div className="font-medium">{source.source} — {source.status.toUpperCase()}</div>
                <div className="text-sm text-muted-foreground">
                  {isGerman ? 'Letzter Erfolg' : 'Last success'}: {source.last_success ? format.date(source.last_success) : '—'} ·
                  {isGerman ? ' Letzter Fehler' : ' Last error'}: {source.last_error ? format.date(source.last_error) : '—'}
                </div>
                {source.data_age_hours !== null && <div className="text-sm">{isGerman ? 'Datenalter' : 'Data age'}: {source.data_age_hours}{'h'}</div>}
                {source.alert && <p role="alert" className="text-sm font-semibold">{sourceAlertText}</p>}
              </div>
            ))}
          </CardContent>
        </Card>
        <Card>
          <CardHeader>
            <CardTitle>{t('organizations.all')}</CardTitle>
            <CardDescription>{t('organizations.allHint')}</CardDescription>
          </CardHeader>
          <CardContent className="grid gap-3">
            {loading ? <p>{t('organizations.loading')}</p> : organizations.length === 0 ? <p>{t('organizations.none')}</p> : organizations.map((org) => (
              <div key={org.id} className="grid gap-3 rounded-lg border p-4 md:grid-cols-[minmax(160px,1fr)_auto] md:items-center">
                <div className="min-w-0">
                  <div className="font-medium">{org.name}</div>
                  <div className="text-sm text-muted-foreground">{t('organizations.summary', { date: format.date(org.created_at), users: format.number(org.user_count), checks: format.number(org.check_count) })}</div>
                  <div className="text-xs text-muted-foreground">{t('organizations.status', { status: t(`organizations.statuses.${org.status}`) })}</div>
                </div>
                <div className="flex flex-wrap gap-2">
                <Button variant="outline" disabled={busy !== null} onClick={() => void toggle(org)}>
                  {org.status === 'suspended' ? t('organizations.reactivate') : t('organizations.suspend')}
                </Button>
                  <Button variant="destructive"
                    disabled={busy !== null || org.status !== 'suspended' || org.user_count !== 0}
                    onClick={() => void remove(org)}>{t('common.delete')}</Button>
                </div>
              </div>
            ))}
          </CardContent>
        </Card>
      </>}
    </div>
  )
}
