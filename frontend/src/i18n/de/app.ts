import type * as en from '../en/app'
import type { Messages } from '../types'

export const dashboard: Messages<typeof en.dashboard> = {
  title: 'Dashboard',
  description: 'Starten Sie eine neue Partnerprüfung und sehen Sie Ihre neuesten Ergebnisse.',
  managePartners: 'Partner verwalten',
  checksThisMonth: 'Prüfungen diesen Monat',
  needsAttention: 'Handlungsbedarf',
  recent: 'Letzte Prüfungen',
  recentHint: 'Die neuesten Prüfläufe Ihrer Organisation.',
  noChecks: 'Noch keine Prüfungen',
  noChecksHint: 'Prüfen Sie Ihren ersten Partner: Alle Register werden in einem Schritt abgefragt.',
  openHistory: 'Verlauf öffnen',
  needsAttentionHint: 'Gelb oder Rot in diesem Monat',
  loadFailed: 'Die letzten Prüfungen konnten nicht geladen werden.',
}

export const guides: Messages<typeof en.guides> = {
  welcome: 'Willkommen bei BizPartnerCheck',
  intro: 'Vier kurze Videos zeigen, was Sie hier tun können.',
  close: 'Videoanleitungen schließen',
  videos: 'Videos',
  videoLabel: 'Video {{number}}: {{title}}',
  start: 'Los geht’s',
  continue: 'Weiter',
  next: 'Nächstes Video',
  previous: 'Vorheriges Video',
  title: 'Videoanleitungen',
  settingsHint: 'Vier kurze Videos: Partner hinzufügen, prüfen, seine Seite lesen und diese Einstellungen.',
  watch: 'Videoanleitungen ansehen',
  items: {
    'add-partner': {
      title: 'Partner hinzufügen',
      description: 'Speichern Sie einen Partner mit seiner UID-Nummer, seiner Firmenbuchnummer oder beiden.',
    },
    'check-partner': {
      title: 'Partner prüfen',
      description: 'Fragen Sie alle Register mit einem Klick ab und sehen Sie die Antworten nebeneinander.',
    },
    'partner-page': {
      title: 'Die Partnerseite lesen',
      description: 'Alles, was die Register gesagt haben: Firmendaten, Geschäftsführung, Gewerbeberechtigungen, Verlauf.',
    },
    settings: {
      title: 'Einstellungen',
      description: 'Helles oder dunkles Design, Ihre eigene UID-Nummer und diese Videoanleitungen.',
    },
  },
}
