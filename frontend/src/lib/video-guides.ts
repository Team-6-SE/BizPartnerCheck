import { useSyncExternalStore } from 'react'
import i18n from '@/i18n'

/** The video guides shown to new users on the dashboard. */

export type VideoGuide = {
  id: 'add-partner' | 'check-partner' | 'partner-page' | 'settings'
}

/**
 * Short screen recordings of the app in public/videos, made with scripts/record-guides.mjs
 * (docs/video-guides.md). Titles and descriptions are in the translations (guides.items).
 */
export const VIDEO_GUIDES: VideoGuide[] = [
  { id: 'add-partner' },
  { id: 'check-partner' },
  { id: 'partner-page' },
  { id: 'settings' },
]

export function guideTitle(guide: VideoGuide): string {
  return i18n.t(`guides.items.${guide.id}.title`)
}

export function guideDescription(guide: VideoGuide): string {
  return i18n.t(`guides.items.${guide.id}.description`)
}

export function videoSource(guide: VideoGuide): string {
  return `/videos/${guide.id}.mp4`
}

export function posterSource(guide: VideoGuide): string {
  return `/videos/${guide.id}.jpg`
}


// --- open / seen ----------------------------------------------------------------------------
// The window opens by itself once per user (first sign-in, also right after registering);
// "seen" is remembered in this browser. Settings can open it again at any time.

const listeners = new Set<() => void>()
let open = false

function seenKey(userId: string): string {
  return `bizpartnercheck.video-guides.seen.${userId}`
}

export function videoGuidesSeen(userId: string): boolean {
  try {
    return window.localStorage.getItem(seenKey(userId)) === '1'
  } catch {
    return false
  }
}

export function markVideoGuidesSeen(userId: string): void {
  try {
    window.localStorage.setItem(seenKey(userId), '1')
  } catch {
    // Storage blocked: the window comes back on the next visit, which is fine.
  }
}

export function setVideoGuidesOpen(value: boolean): void {
  open = value
  listeners.forEach((listener) => listener())
}

/** Opens the video guides (e.g. from Settings). */
export function openVideoGuides(): void {
  setVideoGuidesOpen(true)
}

export function useVideoGuidesOpen(): boolean {
  return useSyncExternalStore(
    (listener) => {
      listeners.add(listener)
      return () => listeners.delete(listener)
    },
    () => open,
    () => false,
  )
}
