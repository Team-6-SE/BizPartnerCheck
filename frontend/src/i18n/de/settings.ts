import type * as en from '../en/settings'
import type { Messages } from '../types'

export const settings: Messages<typeof en.settings> = {
  title: 'Einstellungen',
  description: 'Wie die Anwendung für Sie aussieht und die Daten Ihrer Organisation.',
  loadFailed: 'Einstellungen konnten nicht geladen werden',
  loading: 'Die Einstellungen werden geladen…',
  organization: 'Organisation',
  adminsOnly: 'Nur Administratoren der Organisation können diese Einstellungen ändern.',
  askAdmin:
    'Nur Administratoren der Organisation können diese Einstellungen ändern. Wenden Sie sich an einen Administrator Ihrer Organisation.',
  name: 'Name',
  ownVat: 'Eigene UID-Nummer',
  ownVatHint:
    'Wird bei jeder UID-Prüfung als Anfragender an VIES übermittelt. VIES liefert dann eine Abfragenummer als Nachweis der Prüfung. Ohne sie kann die HFU-Liste nicht abgefragt werden, und Prüfungen österreichischer Partner bleiben gelb.',
  licencePresets: 'Vorausgewählte Gewerbe',
  licencePresetsHint: 'Gewerbe, die beim Start einer neuen Prüfung vorausgewählt sind (demnächst).',
  saved: 'Gespeichert',
  saveChanges: 'Änderungen speichern',
  vatSaved: 'Eigene UID-Nummer {{vat}} gespeichert.',
  vatRemoved: 'Eigene UID-Nummer entfernt.',
  appearance: {
    title: 'Darstellung',
    description: 'Wie BizPartnerCheck in diesem Browser aussieht.',
    theme: 'Design',
    light: { label: 'Hell', hint: 'Standard' },
    dark: { label: 'Dunkel', hint: 'Angenehmer am Abend' },
    system: { label: 'System', hint: 'Wie Ihr Gerät' },
  },
  language: {
    title: 'Sprache',
    description:
      'Die Sprache von BizPartnerCheck in diesem Browser. Ohne Auswahl wird die Sprache Ihres Browsers verwendet.',
  },
}

export const retention: Messages<typeof en.retention> = {
  title: 'Daten und Aufbewahrung',
  description_one:
    'Prüfungen werden {{count}} Jahr aufbewahrt und danach automatisch gelöscht, zusammen mit ihren gespeicherten Ergebnissen und Notizen.',
  description_other:
    'Prüfungen werden {{count}} Jahre aufbewahrt und danach automatisch gelöscht, zusammen mit ihren gespeicherten Ergebnissen und Notizen.',
  exportTitle: 'Alle Prüfungen exportieren',
  exportHint:
    'Eine ZIP-Datei mit jeder Prüfung als JSON und CSV sowie dem PDF-Bericht jeder Prüfung. Jede Prüfung behält ihren Hash und kann daher später noch überprüft werden.',
  reportLanguage: 'Sprache der Berichte',
  reportsEn: 'Berichte auf Englisch',
  reportsDe: 'Berichte auf Deutsch',
  deleteTitle: 'Organisation löschen',
  cannotUndo: 'Dies kann nicht rückgängig gemacht werden',
  deleteWarning:
    'Löscht alle Partner, Prüfungen, gespeicherten Ergebnisse, Notizen, API-Tokens und das Sicherheitsprotokoll von {{name}} sowie die Konten aller Benutzer, auch Ihres. Exportieren Sie die Prüfungen vorher, wenn Sie sie brauchen.',
  confirmLabel: 'Geben Sie zur Bestätigung den Namen der Organisation ein',
  exactly: 'Genau: {{name}}',
  deleting: 'Wird gelöscht…',
  deleteButton: 'Organisation und alle Daten löschen',
}
