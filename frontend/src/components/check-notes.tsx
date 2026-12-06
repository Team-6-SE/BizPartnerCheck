import { useEffect, useId, useState, type FormEvent } from 'react'
import { MessageSquareTextIcon } from 'lucide-react'

import { ApiError } from '@/api/client'
import { addNote, authorText, DECISION_LABELS, listNotes, type CheckNote, type NoteDecision } from '@/api/notes'
import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { Field, FieldError, FieldGroup, FieldLabel } from '@/components/ui/field'
import { NativeSelect, NativeSelectOption } from '@/components/ui/native-select'
import { Spinner } from '@/components/ui/spinner'
import { Textarea } from '@/components/ui/textarea'

const dateFormat = new Intl.DateTimeFormat(undefined, { dateStyle: 'medium', timeStyle: 'short' })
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
          setLoadError(error instanceof ApiError ? error.message : 'The notes could not be loaded.')
        }
      })
    return () => controller.abort()
  }, [runId])

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    if (saving) return
    if (!decision && !text.trim()) {
      setSaveError('Please write a note or choose a decision.')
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
      setSaveError(error instanceof ApiError ? error.message : 'The note could not be saved. Please try again.')
    } finally {
      setSaving(false)
    }
  }

  return (
    <Card>
      <CardHeader>
        <CardTitle>
          <h2>Notes and decisions</h2>
        </CardTitle>
        <CardDescription>
          Your reasoning next to the evidence. Notes are stored apart from the result: the stored result and its hash
          do not change, and notes cannot be edited or deleted later.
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
            Loading notes…
          </p>
        )}
        {notes?.length === 0 && <p className="text-sm text-muted-foreground">No notes yet.</p>}
        {notes && notes.length > 0 && (
          <ol aria-label="Notes" className="flex flex-col divide-y">
            {notes.map((note) => (
              <li key={note.id} className="flex flex-col gap-1 py-3 first:pt-0 last:pb-0">
                <div className="flex flex-wrap items-center gap-x-2 gap-y-1 text-sm">
                  {note.decision ? (
                    <Badge variant={DECISION_VARIANT[note.decision]}>{DECISION_LABELS[note.decision]}</Badge>
                  ) : (
                    <MessageSquareTextIcon aria-hidden className="size-4 text-muted-foreground" />
                  )}
                  <span className="font-medium">{authorText(note.author)}</span>
                  <time dateTime={note.created_at} className="text-xs text-muted-foreground tabular-nums">
                    {dateFormat.format(new Date(note.created_at))}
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
                <FieldLabel htmlFor={`${id}-decision`}>Decision</FieldLabel>
                <NativeSelect
                  id={`${id}-decision`}
                  value={decision}
                  onChange={(event) => setDecision(event.target.value as NoteDecision | '')}
                  disabled={saving}
                >
                  <NativeSelectOption value="">No decision, only a note</NativeSelectOption>
                  <NativeSelectOption value="APPROVED">Approved</NativeSelectOption>
                  <NativeSelectOption value="REJECTED">Rejected</NativeSelectOption>
                  <NativeSelectOption value="ON_HOLD">On hold</NativeSelectOption>
                </NativeSelect>
              </Field>
              <Field data-invalid={saveError ? true : undefined}>
                <FieldLabel htmlFor={`${id}-text`}>Note</FieldLabel>
                <Textarea
                  id={`${id}-text`}
                  value={text}
                  maxLength={MAX_TEXT}
                  onChange={(event) => {
                    setText(event.target.value)
                    if (saveError) setSaveError('')
                  }}
                  placeholder="Why did you decide this way?"
                  disabled={saving}
                  aria-invalid={saveError ? true : undefined}
                  aria-describedby={saveError ? `${id}-error` : undefined}
                />
                <FieldError id={`${id}-error`}>{saveError}</FieldError>
              </Field>
              <div>
                <Button type="submit" disabled={saving}>
                  {saving && <Spinner data-icon="inline-start" />}
                  {saving ? 'Saving…' : 'Add note'}
                </Button>
              </div>
            </FieldGroup>
          </form>
        )}
      </CardContent>
    </Card>
  )
}
