import { useId, useState, type FormEvent } from 'react'
import { useAuth } from 'react-oidc-context'
import { DownloadIcon, Trash2Icon, TriangleAlertIcon } from 'lucide-react'

import { ApiError } from '@/api/client'
import {
  deleteOrganization,
  exportAllChecks,
  nameConfirmed,
  type ExportLanguage,
  type Organization,
} from '@/api/organization'
import { signedOutPath } from '@/auth/oidc'
import { Alert, AlertDescription, AlertTitle } from '@/components/ui/alert'
import { Button } from '@/components/ui/button'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { Field, FieldDescription, FieldError, FieldLabel } from '@/components/ui/field'
import { Input } from '@/components/ui/input'
import { NativeSelect, NativeSelectOption } from '@/components/ui/native-select'
import { Spinner } from '@/components/ui/spinner'
import { useTranslation } from 'react-i18next'
import i18n, { currentLanguage } from '@/i18n'

function errorMessage(error: unknown): string {
  return error instanceof ApiError ? error.message : i18n.t('common.somethingWrong')
}

/**
 * S6.5: how long checks are kept, export of all checks and deleting the organisation.
 * Export and delete are for org admins only (the backend checks it too).
 */
export function DataRetentionSettings({ organization, isOrgAdmin }: { organization: Organization; isOrgAdmin: boolean }) {
  const id = useId()
  const auth = useAuth()
  const { t } = useTranslation()
  // The reports start in the language of the interface (S9.2).
  const [language, setLanguage] = useState<ExportLanguage>(currentLanguage)
  const [exporting, setExporting] = useState(false)
  const [exportError, setExportError] = useState('')
  const [confirmName, setConfirmName] = useState('')
  const [deleting, setDeleting] = useState(false)
  const [deleteError, setDeleteError] = useState('')

  async function handleExport() {
    if (exporting) return
    setExporting(true)
    setExportError('')
    try {
      const { blob, filename } = await exportAllChecks(language)
      const url = URL.createObjectURL(blob)
      const link = document.createElement('a')
      link.href = url
      link.download = filename
      link.click()
      setTimeout(() => URL.revokeObjectURL(url), 1000)
    } catch (error) {
      setExportError(errorMessage(error))
    } finally {
      setExporting(false)
    }
  }

  async function handleDelete(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    if (deleting || !nameConfirmed(confirmName, organization.name)) return
    setDeleting(true)
    setDeleteError('')
    try {
      await deleteOrganization(confirmName.trim())
      // The accounts are gone too: end the session here and leave the app.
      await auth.removeUser().catch(() => undefined)
      window.location.assign(signedOutPath('signed_out'))
    } catch (error) {
      setDeleteError(errorMessage(error))
      setDeleting(false)
    }
  }

  return (
    <Card>
      <CardHeader>
        <CardTitle>
          <h2>{t('retention.title')}</h2>
        </CardTitle>
        <CardDescription>
          {t('retention.description', { count: organization.retention_years })}
        </CardDescription>
      </CardHeader>
      {isOrgAdmin && (
        <CardContent className="flex flex-col gap-6">
          <section aria-labelledby={`${id}-export`} className="flex flex-col gap-3">
            <h3 id={`${id}-export`} className="font-medium">
              {t('retention.exportTitle')}
            </h3>
            <p className="text-sm text-muted-foreground">
              {t('retention.exportHint')}
            </p>
            <div className="flex flex-wrap items-center gap-2">
              <label htmlFor={`${id}-language`} className="sr-only">
                {t('retention.reportLanguage')}
              </label>
              <NativeSelect
                id={`${id}-language`}
                value={language}
                onChange={(event) => setLanguage(event.target.value as ExportLanguage)}
                disabled={exporting}
              >
                <NativeSelectOption value="en">{t('retention.reportsEn')}</NativeSelectOption>
                <NativeSelectOption value="de">{t('retention.reportsDe')}</NativeSelectOption>
              </NativeSelect>
              <Button variant="outline" onClick={() => void handleExport()} disabled={exporting}>
                {exporting ? <Spinner data-icon="inline-start" /> : <DownloadIcon data-icon="inline-start" />}
                {exporting ? t('report.preparing') : t('retention.exportTitle')}
              </Button>
            </div>
            {exportError && (
              <p role="alert" className="text-sm text-destructive">
                {exportError}
              </p>
            )}
          </section>

          <section aria-labelledby={`${id}-delete`} className="flex flex-col gap-3 border-t pt-6">
            <h3 id={`${id}-delete`} className="font-medium text-destructive">
              {t('retention.deleteTitle')}
            </h3>
            <Alert variant="destructive">
              <TriangleAlertIcon />
              <AlertTitle>{t('retention.cannotUndo')}</AlertTitle>
              <AlertDescription>
                {t('retention.deleteWarning', { name: organization.name })}
              </AlertDescription>
            </Alert>
            <form onSubmit={handleDelete} noValidate className="flex flex-col gap-3">
              <Field data-invalid={deleteError ? true : undefined}>
                <FieldLabel htmlFor={`${id}-confirm`}>{t('retention.confirmLabel')}</FieldLabel>
                <Input
                  id={`${id}-confirm`}
                  value={confirmName}
                  onChange={(event) => {
                    setConfirmName(event.target.value)
                    if (deleteError) setDeleteError('')
                  }}
                  placeholder={organization.name}
                  autoComplete="off"
                  spellCheck={false}
                  disabled={deleting}
                  aria-describedby={`${id}-confirm-hint${deleteError ? ` ${id}-confirm-error` : ''}`}
                />
                <FieldDescription id={`${id}-confirm-hint`}>{t('retention.exactly', { name: organization.name })}</FieldDescription>
                <FieldError id={`${id}-confirm-error`}>{deleteError}</FieldError>
              </Field>
              <div>
                <Button
                  type="submit"
                  variant="destructive"
                  disabled={deleting || !nameConfirmed(confirmName, organization.name)}
                >
                  {deleting ? <Spinner data-icon="inline-start" /> : <Trash2Icon data-icon="inline-start" />}
                  {deleting ? t('retention.deleting') : t('retention.deleteButton')}
                </Button>
              </div>
            </form>
          </section>
        </CardContent>
      )}
    </Card>
  )
}
