import type * as en from '../en/common'
import type { Messages } from '../types'

export const common: Messages<typeof en.common> = {
  appName: 'BizPartnerCheck',
  comingSoon: 'Demnächst',
  tryAgain: 'Erneut versuchen',
  loading: 'Wird geladen',
  cancel: 'Abbrechen',
  save: 'Speichern',
  saving: 'Wird gespeichert…',
  delete: 'Löschen',
  close: 'Schließen',
  back: 'Zurück',
  yes: 'Ja',
  no: 'Nein',
  notProvided: 'Nicht angegeben',
  somethingWrong: 'Etwas ist schiefgelaufen. Bitte versuchen Sie es erneut.',
  notAvailable: 'Nicht verfügbar',
  language: 'Sprache',
  languages: { en: 'English', de: 'Deutsch' },
  more: 'Mehr',
  breadcrumb: 'Brotkrümelnavigation',
  toggleSidebar: 'Seitenleiste ein- oder ausblenden',
  sidebar: 'Seitenleiste',
  sidebarHint: 'Zeigt die mobile Seitenleiste an.',
}

export const notFound: Messages<typeof en.notFound> = {
  title: 'Seite nicht gefunden',
  description: 'Diese Seite gibt es nicht oder sie wurde verschoben.',
  emptyTitle: 'Hier ist nichts',
  emptyDescription: 'Prüfen Sie die Adresse oder nutzen Sie das Menü.',
  goToDashboard: 'Zum Dashboard',
}

export const signIn: Messages<typeof en.signIn> = {
  signedInTitle: 'Sie sind angemeldet',
  goToApp: 'Zur Anwendung',
  idle: 'Sie wurden nach {{minutes}} Minuten ohne Aktivität abgemeldet.',
  signedOut: 'Sie sind abgemeldet.',
  intro: 'Melden Sie sich mit der E-Mail-Adresse und dem Passwort Ihres BizPartnerCheck-Kontos an.',
  title: 'Bei BizPartnerCheck anmelden',
  signIn: 'Anmelden',
  unreachable: 'Der Anmeldedienst ist gerade nicht erreichbar. Bitte versuchen Sie es gleich noch einmal.',
  newHere: 'Neu bei BizPartnerCheck?',
  register: 'Unternehmen registrieren',
  notAvailableTitle: 'Anmeldung nicht verfügbar',
  signingInTitle: 'Anmeldung',
  signingIn: 'Sie werden zur Anmeldeseite weitergeleitet…',
  checking: 'Ihre Anmeldung wird geprüft…',
  problemTitle: 'Problem bei der Anmeldung',
  problem:
    'Die Anmeldung konnte nicht abgeschlossen werden: Sie wurde unterbrochen (zum Beispiel durch die Zurück-Taste) oder der Anmeldedienst ist nicht erreichbar.',
}

export const changes: Messages<typeof en.changes> = {
  changedSinceLast: 'Geändert seit der letzten Prüfung: {{change}}',
  none: 'Keine Änderungen seit der vorherigen Prüfung.',
  title: 'Geändert seit der vorherigen Prüfung',
}

export const report: Messages<typeof en.report> = {
  failed: 'Der Bericht konnte nicht heruntergeladen werden. Bitte versuchen Sie es erneut.',
  language: 'Sprache des Berichts',
  preparing: 'Wird erstellt…',
  download: 'PDF herunterladen',
}

export const registration: Messages<typeof en.registration> = {
  title: 'Konto erstellen',
  description: 'Registrieren Sie Ihr Unternehmen und beginnen Sie mit der Überprüfung von Geschäftspartnern.',
  company: 'Firmenname',
  admin: 'Name des Administrators',
  email: 'E-Mail-Adresse',
  vat: 'Umsatzsteuer-ID (optional)',
  submit: 'Konto erstellen',
  submitting: 'Konto wird erstellt…',
  haveAccount: 'Sie haben bereits ein Konto?',
  signIn: 'Anmelden',
  signInUnreachable: 'Der Anmeldedienst ist gerade nicht erreichbar. Bitte versuchen Sie es gleich noch einmal.',
  successTitle: 'Bitte prüfen Sie Ihre E-Mails',
  successHint: 'Öffnen Sie den Link in der E-Mail, um Ihre Adresse zu bestätigen und Ihr Passwort festzulegen. Danach können Sie sich anmelden.',
  duplicateVat: 'Eine Organisation mit dieser UID-Nummer ist bereits registriert.',
  required: 'Dieses Feld ist erforderlich.',
  invalidEmail: 'Bitte geben Sie eine gültige E-Mail-Adresse ein.',
  language: 'Sprache',
  unavailable: 'Der Registrierungsdienst ist noch nicht verbunden.',
  success: 'Registrierung erhalten! Bitte prüfen Sie Ihre E-Mails auf den Bestätigungslink.',
  duplicateEmail: 'Diese E-Mail-Adresse ist bereits registriert.',
  registrationError: 'Die Registrierung ist fehlgeschlagen. Bitte versuchen Sie es erneut.',
}

export const apiErrors: Messages<typeof en.apiErrors> = {
  unreachable: 'Der Server ist nicht erreichbar. Läuft das Backend?',
  sessionEnded: 'Ihre Sitzung ist abgelaufen. Bitte melden Sie sich erneut an.',
  noOrganization: 'Ihr Konto ist keiner Organisation zugeordnet. Bitte wenden Sie sich an Ihren Administrator.',
  signInNotAccepted: 'Der Server akzeptiert Ihre Anmeldung gerade nicht. Bitte versuchen Sie es gleich noch einmal.',
  timeout: 'Der Server hat zu lange nicht geantwortet. Bitte versuchen Sie es erneut.',
  failed: 'Die Anfrage ist fehlgeschlagen ({{status}}). Bitte versuchen Sie es erneut.',
}
