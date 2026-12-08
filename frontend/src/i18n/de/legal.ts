import type * as en from '../en/legal'
import type { Messages } from '../types'

export const legal: Messages<typeof en.legal> = {
  links: {
    label: 'Rechtliche Informationen',
    imprint: 'Impressum',
    privacy: 'Datenschutzerklärung',
    terms: 'Nutzungsbedingungen',
  },
  operator: {
    name: 'BizPartnerCheck, Team 6',
    institution: 'IMC Hochschule für Angewandte Wissenschaften Krems',
    address: 'Piaristengasse 1, 3500 Krems an der Donau, Österreich',
  },
  page: {
    home: 'Startseite von BizPartnerCheck',
    back: 'Zurück zu BizPartnerCheck',
    updated: 'Stand: {{date}}',
  },
  imprint: {
    title: 'Impressum',
    intro: 'Angaben nach § 5 E-Commerce-Gesetz (ECG) und § 25 Mediengesetz (MedienG).',
    sections: {
      operator: {
        title: 'Betreiber und Medieninhaber',
        text: {
          name: '{{operator}}',
          address: '{{address}}',
        },
      },
      contact: {
        title: 'Kontakt',
        text: {
          email: 'E-Mail: {{email}}',
        },
      },
      purpose: {
        title: 'Über diesen Dienst',
        text: {
          project:
            'BizPartnerCheck ist ein Studierendenprojekt an der {{institution}}. Es prüft Geschäftspartner in amtlichen Registern und Listen: VIES, der BMF-Liste der Scheinunternehmen, der HFU-Liste, dem Firmenbuch und GISA.',
          line: 'Blattlinie: Information über BizPartnerCheck und Betrieb des Dienstes.',
        },
      },
      liability: {
        title: 'Haftung für Inhalte und Links',
        text: {
          content:
            'Wir halten die Inhalte dieser Website mit Sorgfalt aktuell. Prüfergebnisse zeigen, was die amtlichen Quellen zum Zeitpunkt der Prüfung angegeben haben; für die Vollständigkeit und Richtigkeit der Quellen können wir nicht einstehen.',
          links:
            'Links führen zu Websites anderer Anbieter, etwa zu den amtlichen Quellen. Für deren Inhalte sind wir nicht verantwortlich.',
        },
      },
    },
  },
  privacy: {
    title: 'Datenschutzerklärung',
    intro:
      'Diese Erklärung beschreibt, welche personenbezogenen Daten BizPartnerCheck verarbeitet, wozu, wie lange und welche Rechte Sie nach der Datenschutz-Grundverordnung (DSGVO) haben. Sie richtet sich an die Nutzerinnen und Nutzer von BizPartnerCheck und an die Personen, deren Namen in den geprüften amtlichen Registern stehen.',
    sections: {
      controller: {
        title: 'Verantwortlich',
        text: {
          controller:
            'Verantwortlich: {{operator}}, {{address}}. E-Mail: {{email}}. Fragen zu Ihren Daten richten Sie bitte an diese Adresse.',
          customers:
            'Eine Organisation, die ihre Geschäftspartner mit BizPartnerCheck prüft, entscheidet selbst, welche Partner sie prüft. Für die Prüfergebnisse einer Organisation ist auch diese Organisation verantwortlich.',
        },
      },
      purposes: {
        title: 'Zwecke',
        list: {
          accounts: 'Konten und Anmeldung: Ihr Konto anlegen, Sie anmelden und Ihnen die Rechte Ihrer Rolle geben.',
          checks: 'Partnerprüfungen: die amtlichen Quellen zu einem Geschäftspartner abfragen und das Ergebnis anzeigen.',
          proof:
            'Nachweis: jede Prüfung als nachträglich unveränderbaren Datensatz aufbewahren, mit der Person, die sie gestartet hat, den Antworten der Quellen und den Notizen und Entscheidungen dazu.',
          security:
            'Sicherheit: Anmeldungen und wichtige Änderungen in einem Sicherheitsprotokoll festhalten, um Missbrauch zu erkennen und aufzuklären.',
          requests: 'Ihre Anfragen beantworten, etwa zum Exportieren oder Löschen von Daten.',
        },
      },
      legalBasis: {
        title: 'Rechtsgrundlagen',
        list: {
          contract:
            'Konten, Prüfungen und Nachweis: Erfüllung des Vertrags mit Ihnen oder Ihrer Organisation (Art. 6 Abs. 1 lit. b DSGVO).',
          records:
            'Aufbewahrung der Prüfungen für 7 Jahre: die Aufbewahrungspflicht für Geschäftsunterlagen (§ 132 BAO) der Organisation, die geprüft hat (Art. 6 Abs. 1 lit. c DSGVO).',
          registers:
            'Daten über Personen in amtlichen Registern: das berechtigte Interesse von Unternehmen, ihre Geschäftspartner zu prüfen, etwa um nicht mit Scheinunternehmen zusammenzuarbeiten oder nicht für Sozialversicherungsbeiträge zu haften (Art. 6 Abs. 1 lit. f DSGVO).',
          security: 'Sicherheitsprotokoll: das berechtigte Interesse an einem sicheren Dienst (Art. 6 Abs. 1 lit. f DSGVO).',
        },
      },
      categories: {
        title: 'Welche Daten',
        list: {
          users: 'Nutzerinnen und Nutzer: Name, E-Mail-Adresse, Rolle und Organisation.',
          activity:
            'Tätigkeiten: wer eine Prüfung gestartet, eine Notiz oder Entscheidung geschrieben oder ein API-Token erstellt oder widerrufen hat, mit Name und E-Mail-Adresse.',
          securityLog:
            'Sicherheitsprotokoll: die E-Mail-Adresse der handelnden und der betroffenen Person sowie die IP-Adresse.',
          partners:
            'Geschäftspartner: Firmenname, UID-Nummer und Firmenbuchnummer. Bei Einzelunternehmen ist der Firmenname der Name einer Person.',
          sources:
            'Antworten der Quellen: Name und Adresse zu einer UID-Nummer (VIES) oder auf der HFU-Liste; Geschäftsführerinnen und Geschäftsführer sowie Gesellschafterinnen und Gesellschafter mit Funktion und Beginn (Firmenbuch); die für eine Gewerbeberechtigung verantwortliche Person (GISA).',
          bmf: 'BMF-Liste der Scheinunternehmen: Namen, Adressen und bei Einzelpersonen das Geburtsdatum, wie vom Finanzministerium veröffentlicht.',
          notStored:
            'Nicht gespeichert: Geburtsdaten, Privatadressen und Staatsbürgerschaft aus dem Firmenbuch, Zahlungsdaten sowie jegliche Tracking- oder Analysedaten. Passwörter liegen nur verschlüsselt beim Anmeldedienst.',
        },
      },
      sources: {
        title: 'Herkunft der Daten',
        text: {
          you: 'Kontodaten und Geschäftspartner stammen von Ihnen oder Ihrer Organisation.',
          registers:
            'Registerdaten stammen aus öffentlichen amtlichen Quellen: VIES (Europäische Kommission), der HFU-Liste (österreichische Sozialversicherung), der Liste der Scheinunternehmen (Bundesministerium für Finanzen), dem Firmenbuch (Bundesministerium für Justiz) und GISA (dem österreichischen Gewerbeinformationssystem).',
        },
      },
      recipients: {
        title: 'Empfänger',
        text: {
          sources:
            'Für eine Prüfung senden wir die UID-Nummer, die Firmenbuchnummer oder den Namen des Partners an die abgefragte Quelle. Für die HFU-Liste wird, wie vom Dienst verlangt, die UID-Nummer Ihrer Organisation als Abfragende mitgesendet.',
          noSale: 'Wir verkaufen keine Daten und geben sie nicht für Werbung weiter.',
          hosting:
            'Der Dienst, seine Datenbank und sein Anmeldedienst laufen auf unserem eigenen Server. E-Mails wie der Registrierungslink oder das Zurücksetzen des Passworts werden über einen Mailanbieter versendet.',
        },
      },
      retention: {
        title: 'Speicherdauer',
        list: {
          checks:
            'Prüfungen mit ihren Datensätzen, Antworten der Quellen, Notizen und Entscheidungen: 7 Jahre nach der Prüfung (§ 132 BAO), danach werden sie automatisch gelöscht.',
          accounts: 'Konten: bis die Person oder die Organisation gelöscht wird.',
          organisation: 'Geschäftspartner, API-Tokens und Sicherheitsprotokoll: bis die Organisation gelöscht wird.',
          bmf: 'Einträge der BMF-Liste: solange sie auf der veröffentlichten Liste stehen; entfernte Einträge werden als entfernt markiert.',
          export:
            'Die Administratorinnen und Administratoren einer Organisation können jederzeit alle Prüfungen exportieren und die Organisation mit allen Daten löschen.',
        },
      },
      storage: {
        title: 'Cookies und Speicher im Browser',
        text: {
          storage:
            'Wir verwenden keine Tracking- oder Werbe-Cookies. Der Anmeldedienst setzt die Cookies, die für die Anmeldung nötig sind. Ihr Browser merkt sich Ihre Sprache und den hellen oder dunklen Modus.',
        },
      },
      rights: {
        title: 'Ihre Rechte',
        list: {
          access: 'Auskunft über Ihre Daten (Art. 15 DSGVO).',
          rectification: 'Berichtigung falscher Daten (Art. 16 DSGVO).',
          erasure:
            'Löschung (Art. 17 DSGVO), außer wir müssen die Daten aufbewahren, etwa für die Aufbewahrungsfrist von 7 Jahren.',
          restriction: 'Einschränkung der Verarbeitung (Art. 18 DSGVO).',
          portability: 'Erhalt Ihrer Daten in einem gängigen Format (Art. 20 DSGVO).',
          objection:
            'Widerspruch gegen eine Verarbeitung aufgrund eines berechtigten Interesses (Art. 21 DSGVO). Das gilt besonders für Personen, deren Daten aus amtlichen Registern stammen.',
        },
        text: {
          contact: 'Um diese Rechte auszuüben, schreiben Sie an {{email}}.',
          complaint:
            'Sie können sich auch bei der österreichischen Datenschutzbehörde beschweren: Barichgasse 40–42, 1030 Wien, dsb.gv.at.',
        },
      },
      security: {
        title: 'Sicherheit',
        text: {
          measures:
            'Verbindungen sind verschlüsselt. Jede Organisation sieht nur ihre eigenen Daten, und jede Person erhält nur die Rechte ihrer Rolle. Jeder Prüfdatensatz hat einen Fingerabdruck, sodass jede spätere Änderung erkannt wird.',
        },
      },
    },
  },
  terms: {
    title: 'Nutzungsbedingungen',
    intro: 'Diese Bedingungen gelten für die Nutzung von BizPartnerCheck, in der Web-App und über die API.',
    sections: {
      service: {
        title: 'Der Dienst',
        text: {
          service:
            'BizPartnerCheck prüft Geschäftspartner in amtlichen Registern und Listen und bewahrt jede Prüfung als Nachweis auf. Es ist ein Studierendenprojekt an der {{institution}}; es kann sich ändern und ist nicht immer verfügbar.',
        },
      },
      results: {
        title: 'Ergebnisse dienen nur der Information',
        text: {
          disclaimer: '{{disclaimer}}',
          sources:
            'Die Quellen können nicht erreichbar, veraltet oder fehlerhaft sein. Eine Quelle, die nicht geantwortet hat, wird als fehlend angezeigt, nie als in Ordnung.',
        },
      },
      accounts: {
        title: 'Konten',
        list: {
          personal: 'Jedes Konto ist persönlich. Halten Sie Ihr Passwort und Ihre API-Tokens geheim.',
          admins: 'Die Administratorinnen und Administratoren einer Organisation entscheiden, wer mit welcher Rolle Zugang hat.',
          report:
            'Melden Sie sich sofort unter {{email}}, wenn Sie glauben, dass jemand anderer Ihr Konto oder ein Token verwendet.',
        },
      },
      use: {
        title: 'Erlaubte Nutzung',
        list: {
          purpose: 'Prüfen Sie Geschäftspartner nur für einen berechtigten geschäftlichen Zweck.',
          people:
            'Verwenden Sie den Dienst nicht, um Informationen über Privatpersonen zu sammeln, etwa durch die Suche nach Namen in den Registern.',
          load: 'Senden Sie nicht mehr Anfragen als nötig und umgehen Sie keine Grenzen oder Sicherheitsmaßnahmen.',
        },
      },
      data: {
        title: 'Daten',
        text: {
          privacy: 'Wie wir mit personenbezogenen Daten umgehen, steht in der Datenschutzerklärung.',
          export: 'Ihre Organisation kann ihre Prüfungen jederzeit exportieren.',
        },
      },
      liability: {
        title: 'Haftung',
        text: {
          liability:
            'Wir haften für Schäden, die vorsätzlich oder grob fahrlässig verursacht wurden, und jedenfalls für Personenschäden. Im Übrigen ist unsere Haftung ausgeschlossen, soweit das Gesetz es erlaubt.',
        },
      },
      law: {
        title: 'Änderungen und anwendbares Recht',
        text: {
          changes: 'Wir können diese Bedingungen ändern; das Datum oben zeigt die Fassung.',
          law: 'Es gilt österreichisches Recht unter Ausschluss seiner Verweisungsnormen.',
        },
      },
    },
  },
}
