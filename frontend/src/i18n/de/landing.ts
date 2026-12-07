import type * as en from '../en/landing'
import type { Messages } from '../types'

export const landing: Messages<typeof en.landing> = {
  pageTitle: 'BizPartnerCheck: Geschäftspartner mit einem Klick prüfen',
  heroHeading: 'BizPartnerCheck: Geschäftspartner in amtlichen Registern prüfen',
  getStarted: 'Jetzt starten',
  learnMore: 'Mehr über BizPartnerCheck erfahren',
  language: 'Sprache dieser Seite',
  signInUnreachable: 'Der Anmeldedienst ist gerade nicht erreichbar. Bitte versuchen Sie es gleich noch einmal.',
  sources: {
    vies: {
      name: 'VIES',
      owner: 'Europäische Kommission',
      question: 'Ist die UID-Nummer gültig, und welcher Name und welche Adresse sind dazu eingetragen?',
    },
    bmf: {
      name: 'BMF-Liste der Scheinunternehmen',
      owner: 'Bundesministerium für Finanzen',
      question: 'Steht der Partner auf der amtlichen Liste der Scheinunternehmen?',
    },
    hfu: {
      name: 'HFU-Liste',
      owner: 'Österreichische Gesundheitskasse (ÖGK)',
      question: 'Steht der Partner auf der HFU-Liste, sodass Sie nicht für seine Sozialversicherungsbeiträge haften?',
    },
    firmenbuch: {
      name: 'Firmenbuch',
      owner: 'Bundesministerium für Justiz',
      question: 'Gibt es das Unternehmen, ist es noch aktiv, und wer führt es?',
    },
    gisa: {
      name: 'GISA',
      owner: 'Bundesministerium für Wirtschaft',
      question: 'Welche Gewerbeberechtigungen hat der Partner, und sind sie aufrecht?',
    },
  },
  registers: { vies: 'VIES', bmf: 'BMF-Liste', hfu: 'HFU-Liste', firmenbuch: 'Firmenbuch', gisa: 'GISA' },
  preview: {
    label: 'Beispielergebnis einer Prüfung',
    checking: 'Wird geprüft',
    foot: 'Heute um 09:41 geprüft. Beispieldaten.',
    results: { vies: 'Gültig', bmf: 'Nicht gelistet', hfu: 'Gelistet', firmenbuch: 'Eingetragen', gisa: 'Aufrechtes Gewerbe' },
  },
  statement: 'Alles mit einem Klick prüfen',
  statementLeadStart:
    'Bevor Sie einen Vertrag unterschreiben oder einen Auftrag vergeben, fragt BizPartnerCheck die EU-Mehrwertsteuerdatenbank und die österreichischen Behörden zu Ihrem Partner. Sie erhalten ',
  statementLeadStrong: 'eine klare Antwort pro Register',
  statementLeadEnd: ', mit dem Zeitpunkt der Prüfung, und können sie später vorzeigen.',
  check: 'Prüfen',
  sourcesTitle: 'Was wir fragen, und wo',
  howTitle: 'Von der Registrierung zum geprüften Partner in Minuten',
  steps: {
    register: {
      title: 'Unternehmen registrieren',
      text: 'Bestätigen Sie Ihre E-Mail-Adresse, legen Sie ein Passwort fest und verbinden Sie eine Authenticator-App.',
    },
    add: {
      title: 'Partner hinzufügen',
      text: 'Mit UID-Nummer, Firmenbuchnummer (FN) oder beidem. Das Format wird schon bei der Eingabe geprüft.',
    },
    check: {
      title: 'Mit einem Klick prüfen',
      text: 'Alle Register werden gleichzeitig gefragt. Jede Antwort zeigt, was sie bedeutet und was als Nächstes zu tun ist.',
    },
  },
  trustTitle: 'Gemacht, um Nachfragen standzuhalten',
  trust: {
    private: {
      title: 'Ihre Partner bleiben Ihre',
      text: 'Jede Organisation sieht nur ihre eigenen Partner und Ergebnisse. Andere haben keinen Zugriff, nicht einmal auf die Tatsache, dass es einen Partner gibt.',
    },
    mfa: {
      title: 'Anmeldung in zwei Schritten',
      text: 'Konten sind durch ein Passwort und eine Authenticator-App geschützt. Jede Anmeldung wird in Ihr Sicherheitsprotokoll geschrieben.',
    },
    proof: {
      title: 'Ergebnisse, die Sie später vorzeigen können',
      text: 'Jedes Ergebnis behält den Zeitpunkt der Prüfung, die Quelle und deren Antwort, damit Sie die Prüfung nachweisen können.',
    },
    minimal: {
      title: 'Nur, was die Prüfung braucht',
      text: 'Von Geschäftsführern und Eigentümern speichern wir Name und Funktion. Geburtsdaten und private Adressen werden nicht gespeichert.',
    },
  },
  closingTitle: 'Beginnen Sie mit Ihrem ersten Partner',
  closingLead: 'Die Registrierung dauert zwei Minuten. Sie brauchen Ihren Firmennamen und eine E-Mail-Adresse.',
  register: 'Unternehmen registrieren',
  signIn: 'Anmelden',
  footer: 'BizPartnerCheck ist ein Studierendenprojekt von Team 6 an der IMC Krems, 2026.',
}
