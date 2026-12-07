import type * as en from '../en/results'
import type { Messages } from '../types'

export const results: Messages<typeof en.results> = {
  notApplicable: 'Nicht zutreffend',
  error: 'Fehler',
  labels: {
    vies: { OK: 'Gültig', FINDING: 'Ungültig', REVIEW: 'Bitte prüfen' },
    bmf: { OK: 'Nicht gelistet', FINDING: 'Gelistet', REVIEW: 'Mögliche Übereinstimmung' },
    hfu: { OK: 'Gelistet', FINDING: 'Nicht gelistet', REVIEW: 'Bitte prüfen' },
    firmenbuch: { OK: 'Eingetragen', FINDING: 'Auffällig', REVIEW: 'Bitte prüfen' },
    gisa: { OK: 'Aktive Gewerbeberechtigung', FINDING: 'Keine aktive Gewerbeberechtigung', REVIEW: 'Bitte prüfen' },
  },
  sources: { bmf: 'BMF-Liste', hfu: 'HFU-Liste' },
  notInRegister: 'Nicht im Firmenbuch',
  noLicenceFound: 'Keine Gewerbeberechtigung gefunden',
  function: 'Funktion',
  licenceSummary_one: '{{count}} Gewerbeberechtigung, {{active}} aktiv',
  licenceSummary_other: '{{count}} Gewerbeberechtigungen, {{active}} aktiv',
  licenceState: {
    active: 'Aktiv',
    suspended: 'Ruhend',
    ended: 'Beendet',
    unknown: 'Status unklar',
  },
}

export const overall: Messages<typeof en.overall> = {
  title: 'Gesamtergebnis',
  badgeLabel: 'Gesamtergebnis: {{level}}. Ergebnis öffnen.',
  announce: 'Gesamtergebnis: {{level}}.',
  noExplanation: 'Die Quelle hat keine Erklärung geliefert.',
  source: 'Quelle',
  retrieved: 'Abgerufen',
  dataAge: 'Alter der Daten',
  listAsOf: 'Liste vom',
  noAnswer: 'Diese Quelle hat nicht geantwortet, daher fehlt ihr Ergebnis.',
  notChecked: 'Nicht geprüft',
  notSetUp: '{{source}} ist auf diesem Server nicht eingerichtet und wurde daher nicht geprüft.',
  sourceDescriptions: {
    VIES: 'EU-VIES-Dienst (Europäische Kommission)',
    BMF: 'BMF-Liste der Scheinunternehmen (Bundesministerium für Finanzen)',
    HFU: 'HFU-Liste (ÖGK, Österreichische Gesundheitskasse)',
    FIRMENBUCH: 'Firmenbuch (österreichisches Firmenbuch, JustizOnline)',
    GISA: 'GISA (österreichisches Gewerbeinformationssystem)',
  },
  levelTitle: {
    GREEN: 'Grün: keine Probleme gefunden',
    YELLOW: 'Gelb: nicht bestätigt',
    RED: 'Rot: Problem gefunden',
  },
  levelShort: { GREEN: 'Grün', YELLOW: 'Gelb', RED: 'Rot' },
  minutes_one: '{{count}} Minute',
  minutes_other: '{{count}} Minuten',
  hours_one: '{{count}} Stunde',
  hours_other: '{{count}} Stunden',
  days_one: '{{count}} Tag',
  days_other: '{{count}} Tage',
  age: {
    notAsked: 'Nicht abgefragt, die Quelle trifft nicht zu',
    noData: 'Keine Daten erhalten',
    live: 'Aktuelle Antwort der Quelle',
    listAge: 'Liste war {{duration}} alt',
  },
  kind: {
    problem: 'Problem gefunden',
    missing: 'Information fehlt',
    review: 'Bitte prüfen',
    'not-applicable': 'Trifft nicht zu',
    fine: 'Kein Problem',
  },
  disclaimer:
    'Dieses Ergebnis dient nur zur Information. Es zeigt, was die amtlichen Quellen zum Zeitpunkt der Prüfung angegeben haben. Die Entscheidung, ob Sie mit diesem Partner zusammenarbeiten, liegt bei Ihnen.',
}

export const checkResult: Messages<typeof en.checkResult> = {
  viesNoDetails: 'Name und Adresse werden von diesem Land nicht weitergegeben.',
  consultationNumber: 'Abfragenummer',
  listAsOf: 'Liste vom',
  olderThan24h: '(älter als 24 Stunden)',
  legalForm: 'Rechtsform',
  seat: 'Sitz',
  registerNumber: 'Firmenbuchnr.',
  registerFlags: 'Hinweise im Firmenbuch',
  ended: '(beendet)',
  persons: 'Geschäftsführung und Gesellschafter',
  nameNotGiven: 'Name nicht angegeben',
  since: 'seit {{date}}',
  licences: 'Gewerbeberechtigungen',
  licence: 'Gewerbeberechtigung',
  responsiblePerson: 'Gewerberechtliche Geschäftsführung:',
  noManager: 'keine eingetragen (der Inhaber ist verantwortlich)',
}
