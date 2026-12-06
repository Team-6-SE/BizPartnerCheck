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

function errorMessage(error: unknown): string {
  return error instanceof ApiError ? error.message : 'Something went wrong. Please try again.'
}

/**
 * S6.5: how long checks are kept, export of all checks and deleting the organisation.
 * Export and delete are for org admins only (the backend checks it too).
 */
export function DataRetentionSettings({ organization, isOrgAdmin }: { organization: Organization; isOrgAdmin: boolean }) {
  const id = useId()
  const auth = useAuth()
  const [language, setLanguage] = useState<ExportLanguage>('en')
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
          <h2>Data and retention</h2>
        </CardTitle>
        <CardDescription>
          Checks are kept for {organization.retention_years} years and then deleted automatically, together with their
          stored results and notes.
        </CardDescription>
      </CardHeader>
      {isOrgAdmin && (
        <CardContent className="flex flex-col gap-6">
          <section aria-labelledby={`${id}-export`} className="flex flex-col gap-3">
            <h3 id={`${id}-export`} className="font-medium">
              Export all checks
            </h3>
            <p className="text-sm text-muted-foreground">
              One ZIP file with every check as JSON and CSV, and the PDF report of each check. Each check keeps its hash,
              so it can still be verified later.
            </p>
            <div className="flex flex-wrap items-center gap-2">
              <label htmlFor={`${id}-language`} className="sr-only">
                Language of the reports
              </label>
              <NativeSelect
                id={`${id}-language`}
                value={language}
                onChange={(event) => setLanguage(event.target.value as ExportLanguage)}
                disabled={exporting}
              >
                <NativeSelectOption value="en">Reports in English</NativeSelectOption>
                <NativeSelectOption value="de">Reports in German</NativeSelectOption>
              </NativeSelect>
              <Button variant="outline" onClick={() => void handleExport()} disabled={exporting}>
                {exporting ? <Spinner data-icon="inline-start" /> : <DownloadIcon data-icon="inline-start" />}
                {exporting ? 'Preparing…' : 'Export all checks'}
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
              Delete organization
            </h3>
            <Alert variant="destructive">
              <TriangleAlertIcon />
              <AlertTitle>This cannot be undone</AlertTitle>
              <AlertDescription>
                Deletes all partners, checks, stored results, notes, API tokens and the security log of{' '}
                {organization.name}, and the accounts of all its users, including yours. Export the checks first if you
                need them.
              </AlertDescription>
            </Alert>
            <form onSubmit={handleDelete} noValidate className="flex flex-col gap-3">
              <Field data-invalid={deleteError ? true : undefined}>
                <FieldLabel htmlFor={`${id}-confirm`}>Type the organization name to confirm</FieldLabel>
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
                <FieldDescription id={`${id}-confirm-hint`}>Exactly: {organization.name}</FieldDescription>
                <FieldError id={`${id}-confirm-error`}>{deleteError}</FieldError>
              </Field>
              <div>
                <Button
                  type="submit"
                  variant="destructive"
                  disabled={deleting || !nameConfirmed(confirmName, organization.name)}
                >
                  {deleting ? <Spinner data-icon="inline-start" /> : <Trash2Icon data-icon="inline-start" />}
                  {deleting ? 'Deleting…' : 'Delete organization and all data'}
                </Button>
              </div>
            </form>
          </section>
        </CardContent>
      )}
    </Card>
  )
}
