# BizPartnerCheck Benutzerhandbuch (Release 1.0)

[English version](en.md)

BizPartnerCheck prüft Geschäftspartner von Bauunternehmen in einem Schritt gegen amtliche österreichische und
EU-Quellen und bewahrt jedes Ergebnis als Nachweis auf. Dieses Handbuch zeigt alle wichtigen Abläufe. Die
Screenshots zeigen Testdaten.

> **Hinweis zur Sprache:** Die Registrierungs- und Anmeldeseiten gibt es auf Deutsch und Englisch. Die
> Oberfläche der App selbst ist in Release 1.0 auf Englisch. Schaltflächen und Menüs sind deshalb hier mit
> ihrem englischen Namen **fett** geschrieben, z. B. **Partners**.

**Inhalt**

1. [Unternehmen registrieren](#1-unternehmen-registrieren)
2. [Anmelden](#2-anmelden)
3. [Das Dashboard](#3-das-dashboard)
4. [Partner anlegen](#4-partner-anlegen)
5. [Partner prüfen](#5-partner-prüfen)
6. [Das Ergebnis lesen](#6-das-ergebnis-lesen)
7. [Die Partnerseite](#7-die-partnerseite)
8. [Frühere Prüfungen finden: History](#8-frühere-prüfungen-finden-history)
9. [Partner bearbeiten, archivieren und wiederherstellen](#9-partner-bearbeiten-archivieren-und-wiederherstellen)
10. [Benutzer verwalten (Organisations-Admins)](#10-benutzer-verwalten-organisations-admins)
11. [Sicherheitsprotokoll (Organisations-Admins)](#11-sicherheitsprotokoll-organisations-admins)
12. [Einstellungen](#12-einstellungen)
13. [Rollen im Überblick](#13-rollen-im-überblick)
14. [Fragen und Probleme](#14-fragen-und-probleme)

---

## 1. Unternehmen registrieren

Das ist nur einmal pro Unternehmen nötig. Wenn Sie schon von einer Kollegin oder einem Kollegen eingeladen
wurden, lesen Sie bei [Anmelden](#2-anmelden) weiter.

1. Öffnen Sie die Adresse von BizPartnerCheck und wählen Sie **Register your company**.
2. Wählen Sie oben **Deutsch** oder **English**. Die Anmeldeseiten verwenden später dieselbe Sprache.
3. Geben Sie Firmenname, Ihren Namen und Ihre E-Mail-Adresse ein. Die UID-Nummer des Unternehmens ist optional.
4. Wählen Sie **Create Account** (Konto erstellen). Sie erhalten eine E-Mail. Öffnen Sie den Link, bestätigen
   Sie Ihre Adresse und legen Sie ein Passwort fest.

![Registrierungsformular](images/register.png)

Sie sind jetzt **Organisations-Admin** Ihres Unternehmens und können Kolleginnen und Kollegen einladen (Abschnitt 10).

## 2. Anmelden

Geben Sie E-Mail-Adresse und Passwort ein und wählen Sie **Anmelden** (**Sign In**). Über **Passwort vergessen?**
(**Forgot Password?**) erhalten Sie eine E-Mail mit einem Link zum Festlegen eines neuen Passworts.

![Anmeldeseite](images/sign-in.png)

**Organisations-Admins** bestätigen jede Anmeldung zusätzlich mit einem Einmalcode. Bei der ersten Anmeldung
richten Sie dafür eine Authenticator-App ein (z. B. Microsoft Authenticator oder Google Authenticator):

1. Installieren Sie die App auf Ihrem Handy.
2. Scannen Sie den QR-Code mit der App.
3. Geben Sie den 6-stelligen Code aus der App ein, geben Sie dem Gerät einen Namen (z. B. „Diensthandy") und
   bestätigen Sie.

![Authenticator-App einrichten](images/authenticator-setup.png)

Danach geben Sie nach dem Passwort jeweils den aktuellen Code aus der App ein. Handy verloren? Bitten Sie die
Person, die BizPartnerCheck für Ihr Unternehmen betreibt, die App zurückzusetzen.

Zu Ihrer Sicherheit:

- Nach **5 falschen Passwörtern** ist Ihr Konto für einige Minuten gesperrt.
- Nach **30 Minuten** ohne Aktivität werden Sie automatisch abgemeldet.
- Abmelden: unten links auf Ihren Namen → **Sign Out**.

Beim ersten Besuch öffnet sich ein Fenster mit vier kurzen **Video-Anleitungen**. Schließen Sie es mit **×**;
unter **Settings** können Sie die Videos jederzeit wieder ansehen.

## 3. Das Dashboard

Das Dashboard ist die Startseite nach der Anmeldung. Es zeigt, wie viele Partner Ihre Organisation hat, und führt
zu **Partners**. Das Menü links führt zu allen Seiten:

| Menü | Was Sie dort finden |
|---|---|
| **Dashboard** | Startseite |
| **New Check** | Vorschau des Prüfformulars in einem Schritt (kommt in einem späteren Release; bis dahin über **Partners** prüfen) |
| **History** | Alle Prüfungen Ihrer Organisation |
| **Partners** | Partner anlegen, prüfen und verwalten |
| **API Tokens** | ERP- oder Buchhaltungssoftware anbinden (kommt in einem späteren Release) |
| **Users** | Kolleginnen und Kollegen einladen und Rollen vergeben (Organisations-Admins) |
| **Settings** | Aussehen der App, Video-Anleitungen, Daten Ihrer Organisation |
| **Organizations** | Kundenorganisationen (nur Plattform-Administratoren, siehe Installationsanleitung) |

![Dashboard](images/dashboard.png)

## 4. Partner anlegen

1. Öffnen Sie **Partners**.
2. Geben Sie unter **Add Partner** mindestens eine Nummer ein:
   - **VAT number** (UID-Nummer): Ländercode und Nummer, z. B. `ATU12345678` oder `DE123456789`.
   - **Company register number (FN)**: die österreichische Firmenbuchnummer, z. B. `123456a`.
   Mit FN werden auch Firmenbuch und GISA (Gewerberechte) geprüft. Geben Sie sie daher an, wann immer möglich.
3. **Company name** (Firmenname) ist optional und hilft, den Partner später zu finden.
4. Wählen Sie **Add Partner**.

![Partner anlegen](images/partners-add.png)

Die Nummern werden vor dem Speichern auf das richtige Format geprüft. Jeder Partner kann pro Organisation nur
einmal angelegt werden: Ist die Nummer schon vergeben, zeigt das Formular einen Hinweis.

## 5. Partner prüfen

Wählen Sie in der Partnerliste neben dem Partner **Check** (später **Check Again**). Nach wenigen Sekunden zeigt
jede Spalte die Antwort der jeweiligen Quelle:

| Spalte | Quelle | Was sie aussagt |
|---|---|---|
| **VIES result** | EU-Kommission | Ist die UID-Nummer gültig? Zeigt den eingetragenen Namen und die Adresse. |
| **BMF list** | Bundesministerium für Finanzen | Steht der Partner auf der Liste der Scheinunternehmen? |
| **HFU list** | ÖGK | Steht der Partner auf der HFU-Liste? Wenn ja, müssen Sie für die Auftraggeberhaftung keine 25 % der Zahlungen einbehalten. |
| **Firmenbuch** | Österreichisches Firmenbuch | Ist das Unternehmen eingetragen, oder gelöscht, insolvent oder in Liquidation? |
| **GISA** | Gewerbeinformationssystem Austria | Hat der Partner ein aktives Gewerberecht? |

Neben **Check Again** erscheint das **Gesamtergebnis**: Green (Grün), Yellow (Gelb) oder Red (Rot). Ein Klick
darauf öffnet das vollständige Ergebnis.

![Partnerliste nach den Prüfungen](images/partners-list.png)

Jede Prüfung wird mit Datum, Uhrzeit und der Antwort jeder Quelle gespeichert. Eine neue Prüfung überschreibt
nie eine alte.

## 6. Das Ergebnis lesen

Die Ergebnisseite zeigt, wer den Partner wann geprüft hat, oben das Gesamtergebnis und darunter eine Karte pro
Quelle. **Partner history** listet alle Prüfungen dieses Partners, **Back to partner** öffnet die Partnerseite und
**Check again** startet eine neue Prüfung. Die Zeile mit dem Schloss besagt, dass dieses Ergebnis gespeichert ist
und nie mehr geändert werden kann, auch nicht von einem Admin.

**Download PDF** speichert einen Prüfbericht als Nachweis, auf Deutsch oder Englisch (Sprache neben der
Schaltfläche wählen). Der Bericht wird aus dem gespeicherten, versiegelten Datensatz erstellt und zeigt dessen
Prüfsumme (Hash). Sie können ihn ablegen oder einer Prüferin oder einem Prüfer geben. Jeder Download wird im
Sicherheitsprotokoll vermerkt.

![Prüfergebnis](images/check-result.png)

| Gesamtergebnis | Bedeutung | Was tun? |
|---|---|---|
| **Green: no problems found** (Grün) | Alle Quellen haben geantwortet und nichts gefunden. | Sie können wie gewohnt weitermachen. |
| **Yellow** (Gelb, bitte prüfen) | Etwas konnte nicht bestätigt werden: Eine Quelle hat nicht geantwortet, Angaben fehlen, oder ein möglicher Treffer muss von einer Person angesehen werden (z. B. ein Treffer nur über den Namen). | Lesen Sie die gelben Karten. Prüfen Sie später erneut oder klären Sie den Punkt selbst. |
| **Red: problem found** (Rot) | Mindestens eine Quelle hat ein Problem gefunden, z. B. ungültige UID-Nummer, Partner auf der BMF-Liste, kein aktives Gewerbe. | Lesen Sie die roten Karten und klären Sie das Problem, bevor Sie Aufträge vergeben oder zahlen. |

Jede Karte erklärt in einfachen Worten, was die Quelle geantwortet hat, wann sie gefragt wurde (**Retrieved**)
und wie aktuell die Daten sind (**Data age**). **Not checked** bedeutet: Die Quelle ist auf Ihrem Server nicht
eingerichtet (Firmenbuch oder GISA ohne Schlüssel) oder trifft auf diesen Partner nicht zu.

Das Ergebnis dient nur zur Information. Es zeigt, was die amtlichen Quellen zum Zeitpunkt der Prüfung gemeldet
haben. Die Entscheidung, ob Sie mit einem Partner arbeiten, bleibt bei Ihnen.

## 7. Die Partnerseite

Wählen Sie in der Partnerliste **View details**, um alles zu einem Partner zu sehen:

- **Company information**: Nummern, Status, wann der Partner angelegt und geändert wurde.
- **Latest results**: die neueste Antwort jeder Quelle, mit Details wie den Geschäftsführern aus dem
  Firmenbuch oder allen Gewerberechten aus GISA.
- **Check again**: startet von hier aus eine neue Prüfung.
- **Check history**: alle gespeicherten Prüfungen dieses Partners, die neueste zuerst.

![Partnerseite](images/partner-page.png)

## 8. Frühere Prüfungen finden: History

**History** listet alle Prüfungen Ihrer Organisation, die neueste zuerst, 20 pro Seite. Filtern Sie nach
Partnername, UID- oder FN-Nummer, Zeitraum (**From**, **To**), Gesamtergebnis (**Overall result**) und wer
geprüft hat (**Checked by**). „Incomplete" unter einem Ergebnis heißt, dass nicht alle Quellen rechtzeitig
geantwortet haben.

![History](images/history.png)

**Open** zeigt das gespeicherte Ergebnis genau so, wie es zum Zeitpunkt der Prüfung war (die Ergebnisseite aus
[Abschnitt 6](#6-das-ergebnis-lesen)). Gespeicherte Prüfungen kann niemand ändern. Sie dienen deshalb als
Nachweis, dass Sie den Partner geprüft haben. Prüfungen archivierter Partner bleiben in der History.

## 9. Partner bearbeiten, archivieren und wiederherstellen

In der Partnerliste:

- **Edit** ändert den Firmennamen oder ergänzt eine fehlende UID- oder FN-Nummer. Gespeicherte Ergebnisse
  bleiben unverändert; mit **Check Again** werden die Quellen zur neuen Nummer gefragt.
- **Archive** blendet einen Partner aus, mit dem Sie nicht mehr arbeiten. Seine Prüfungen bleiben erhalten.
  Archivierte Partner können nicht geprüft werden.
- **Archived Partners** zeigt die archivierten Partner; **Restore** holt einen zurück in die Liste.

Über das Suchfeld finden Sie Partner nach Name, UID- oder FN-Nummer; sortieren können Sie nach Anlagedatum,
Name oder Nummer.

## 10. Benutzer verwalten (Organisations-Admins)

Öffnen Sie **Users**.

**Kollegin oder Kollegen einladen**: Name und E-Mail eingeben, eine Rolle wählen (siehe Abschnitt 13) und
**Invite user** wählen. Die eingeladene Person erhält eine E-Mail und legt ein Passwort fest; der Link gilt
sieben Tage. Bis die E-Mail bestätigt ist, können Sie die Einladung aus der Liste erneut senden.

![Benutzer](images/users.png)

**Mitglied ändern**: andere Rolle wählen und **Save role**; **Deactivate** sperrt die Anmeldung, das Konto bleibt
bestehen; **Remove** löscht es. Der letzte aktive Organisations-Admin kann weder entfernt noch herabgestuft
werden, damit Ihre Organisation nie ohne Admin ist.

## 11. Sicherheitsprotokoll (Organisations-Admins)

**Security Log** zeigt, wer sich angemeldet hat oder es erfolglos versucht hat, wer Benutzer und Rollen geändert
und wer Daten exportiert hat, jeweils mit Zeit und IP-Adresse. Filtern Sie nach Ereignis (**Event**) und Datum.
**Export CSV** lädt die angezeigten Einträge herunter (auch der Export selbst wird protokolliert).

![Sicherheitsprotokoll](images/security-log.png)

**Manage two-factor sign-in** öffnet Ihre Kontoseite, wo Sie z. B. eine zweite Authenticator-App hinzufügen können.

## 12. Einstellungen

- **Appearance** (Aussehen): **Light** (hell), **Dark** (dunkel) oder **System** (wie Ihr Gerät). Wird in diesem
  Browser gespeichert.
- **Video Guides**: die vier kurzen Einführungsvideos erneut ansehen.
- **Organization** (nur Organisations-Admins): Firmenname und **Own VAT Number** (eigene UID-Nummer). Mit Ihrer
  eigenen UID-Nummer liefert VIES bei jeder UID-Prüfung eine Abfragenummer (Konsultationsnummer), den amtlichen
  Nachweis, dass die Prüfung stattgefunden hat.

![Einstellungen](images/settings.png)

## 13. Rollen im Überblick

| | Reviewer (Leser) | Checker (Prüfer) | Organisations-Admin |
|---|:-:|:-:|:-:|
| Partner, Ergebnisse und History sehen | ✓ | ✓ | ✓ |
| Partner anlegen, bearbeiten, archivieren und prüfen | | ✓ | ✓ |
| Benutzer einladen, Rollen ändern | | | ✓ |
| Sicherheitsprotokoll sehen, Organisationsdaten ändern | | | ✓ |
| Einmalcode bei jeder Anmeldung | | | verpflichtend |

Sie sehen immer nur die Daten Ihrer eigenen Organisation.

## 14. Fragen und Probleme

| Problem | Lösung |
|---|---|
| „Ungültiger Benutzername oder Passwort" trotz richtigem Passwort | Ihr Konto ist nach 5 Fehlversuchen gesperrt. Warten Sie 5 Minuten und versuchen Sie es erneut. |
| Der Einmalcode wird abgelehnt | Prüfen Sie, ob die Uhrzeit Ihres Handys automatisch gestellt wird. Jeder Code gilt nur einmal; warten Sie auf den nächsten. |
| Eine Quelle zeigt **Error** | Die Quelle hat nicht rechtzeitig geantwortet. Das Gesamtergebnis ist gelb. Wählen Sie später **Check Again**. |
| Die BMF-Liste zeigt ein Datum, das älter als ein Tag ist | Die Liste konnte nicht aktualisiert werden. Das Ergebnis weist darauf hin; informieren Sie die Person, die BizPartnerCheck betreibt. |
| Firmenbuch oder GISA zeigen **Not checked** | Der Partner hat keine FN-Nummer (mit **Edit** ergänzen), oder diese Quellen sind auf Ihrem Server nicht eingerichtet. |
| Ich sehe **Users** oder **Security Log** nicht | Diese Seiten sind nur für Organisations-Admins. |
| Ich kann keine Partner anlegen oder prüfen | Ihre Rolle ist Reviewer. Bitten Sie einen Organisations-Admin um die Rolle Checker. |
