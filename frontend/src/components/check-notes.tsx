import { useEffect, useId, useState, type FormEvent } from 'react'
import { MessageSquareTextIcon } from 'lucide-react'

import { ApiError } from '@/api/client'
import { addNote, authorText, decisionLabel, listNotes, type CheckNote, type NoteDecision } from '@/api/notes'
import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { Field, FieldError, FieldGroup, FieldLabel } from '@/components/ui/field'
import { NativeSelect, NativeSelectOption } from '@/components/ui/native-select'
import { Spinner } from '@/components/ui/spinner'
import { Textarea } from '@/components/ui/textarea'
import { useTranslation } from 'react-i18next'
import { useFormat } from '@/i18n/format'
import i18n from '@/i18n'

const MAX_TEXT = 2000

const DECISION_VARIANT: Record<NoteDecision, 'default' | 'destructive' | 'secondary'> = {
  APPROVED: 'default',
  REJECTED: 'destructive',
  ON_HOLD: 'secondary',
}

/**
 * S6.4: notes and decisions on a finished check run. Notes are kept apart from the
 * stored result: adding one never changes the evidence record or its hash. They cannot
 * be changed or deleted. Reviewers only read (the backend refuses their notes too).
 */
export function CheckNotes({ runId, mayWrite }: { runId: string; mayWrite: boolean }) {
  const id = useId()
  const { t } = useTranslation()
  const format = useFormat()
  const [notes, setNotes] = useState<CheckNote[] | null>(null)
  const [loadError, setLoadError] = useState('')
  const [decision, setDecision] = useState<NoteDecision | ''>('')
  const [text, setText] = useState('')
  const [saving, setSaving] = useState(false)
  const [saveError, setSaveError] = useState('')

  useEffect(() => {
    const controller = new AbortController()
    listNotes(runId, controller.signal)
      .then((found) => setNotes(found))
      .catch((error: unknown) => {
        if (!controller.signal.aborted) {
          setLoadError(error instanceof ApiError ? error.message : i18n.t('notes.loadFailed'))
        }
      })
    return () => controller.abort()
  }, [runId])

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    if (saving) return
    if (!decision && !text.trim()) {
      setSaveError(t('notes.empty'))
      return
    }
    setSaving(true)
    setSaveError('')
    try {
      const note = await addNote(runId, { decision: decision || null, text })
      setNotes((current) => [...(current ?? []), note])
      setDecision('')
      setText('')
    } catch (error) {
      setSaveError(error instanceof ApiError ? error.message : t('notes.saveFailed'))
    } finally {
      setSaving(false)
    }
  }

  return (
    <Card>
      <CardHeader>
        <CardTitle>
          <h2>{t('notes.title')}</h2>
        </CardTitle>
        <CardDescription>
          {t('notes.description')}
        </CardDescription>
      </CardHeader>
      <CardContent className="flex flex-col gap-4">
        {loadError && (
          <p role="alert" className="text-sm text-destructive">
            {loadError}
          </p>
        )}
        {notes === null && !loadError && (
          <p role="status" className="flex items-center gap-2 text-sm text-muted-foreground">
            <Spinner />
            {t('notes.loading')}
          </p>
        )}
        {notes?.length === 0 && <p className="text-sm text-muted-foreground">{t('notes.none')}</p>}
        {notes && notes.length > 0 && (
          <ol aria-label={t('notes.list')} className="flex flex-col divide-y">
            {notes.map((note) => (
              <li key={note.id} className="flex flex-col gap-1 py-3 first:pt-0 last:pb-0">
                <div className="flex flex-wrap items-center gap-x-2 gap-y-1 text-sm">
                  {note.decision ? (
                    <Badge variant={DECISION_VARIANT[note.decision]}>{decisionLabel(note.decision)}</Badge>
                  ) : (
                    <MessageSquareTextIcon aria-hidden className="size-4 text-muted-foreground" />
                  )}
                  <span className="font-medium">{authorText(note.author)}</span>
                  <time dateTime={note.created_at} className="text-xs text-muted-foreground tabular-nums">
                    {format.dateTime(note.created_at)}
                  </time>
                </div>
                {note.text && <p className="text-sm whitespace-pre-line text-pretty">{note.text}</p>}
              </li>
            ))}
          </ol>
        )}

        {mayWrite && (
          <form onSubmit={handleSubmit} noValidate className="border-t pt-4">
            <FieldGroup>
              <Field>
                <FieldLabel htmlFor={`${id}-decision`}>{t('notes.decision')}</FieldLabel>
                <NativeSelect
                  id={`${id}-decision`}
                  value={decision}
                  onChange={(event) => setDecision(event.target.value as NoteDecision | '')}
                  disabled={saving}
                >
                  <NativeSelectOption value="">{t('notes.noDecision')}</NativeSelectOption>
                  <NativeSelectOption value="APPROVED">{decisionLabel('APPROVED')}</NativeSelectOption>
                  <NativeSelectOption value="REJECTED">{decisionLabel('REJECTED')}</NativeSelectOption>
                  <NativeSelectOption value="ON_HOLD">{decisionLabel('ON_HOLD')}</NativeSelectOption>
                </NativeSelect>
              </Field>
              <Field data-invalid={saveError ? true : undefined}>
                <FieldLabel htmlFor={`${id}-text`}>{t('notes.note')}</FieldLabel>
                <Textarea
                  id={`${id}-text`}
                  value={text}
                  maxLength={MAX_TEXT}
                  onChange={(event) => {
                    setText(event.target.value)
                    if (saveError) setSaveError('')
                  }}
                  placeholder={t('notes.placeholder')}
                  disabled={saving}
                  aria-invalid={saveError ? true : undefined}
                  aria-describedby={saveError ? `${id}-error` : undefined}
                />
                <FieldError id={`${id}-error`}>{saveError}</FieldError>
              </Field>
              <div>
                <Button type="submit" disabled={saving}>
                  {saving && <Spinner data-icon="inline-start" />}
                  {saving ? t('common.saving') : t('notes.add')}
                </Button>
              </div>
            </FieldGroup>
          </form>
        )}
      </CardContent>
    </Card>
  )
}
