import { request } from './client'
import i18n from '@/i18n'

/** A decision on a check (S6.4); null is a plain note. */
export type NoteDecision = 'APPROVED' | 'REJECTED' | 'ON_HOLD'

export type CheckNote = {
  id: string
  run_id: string
  decision: NoteDecision | null
  text: string | null
  author: { type: string; id: string; name: string | null; email: string | null }
  created_at: string
}

export function decisionLabel(decision: NoteDecision): string {
  return i18n.t(`notes.decisions.${decision}`)
}

/** "Anna Muster (anna@example.com)", or what is known of the author. */
export function authorText(author: CheckNote['author']): string {
  if (author.name && author.email) return `${author.name} (${author.email})`
  return (
    author.name ||
    author.email ||
    (author.type === 'api_token' ? i18n.t('notes.apiToken') : i18n.t('notes.user', { id: author.id }))
  )
}

/** The notes of a run, oldest first. */
export function listNotes(runId: string, signal?: AbortSignal): Promise<CheckNote[]> {
  return request<CheckNote[]>(`/runs/${encodeURIComponent(runId)}/notes`, { signal })
}

/** Add a note or decision. Notes cannot be changed or deleted later. */
export function addNote(runId: string, note: { decision: NoteDecision | null; text: string }): Promise<CheckNote> {
  return request<CheckNote>(`/runs/${encodeURIComponent(runId)}/notes`, {
    method: 'POST',
    body: JSON.stringify({ decision: note.decision, text: note.text.trim() || null }),
  })
}
