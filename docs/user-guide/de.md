# BizPartnerCheck Benutzerhandbuch (Release 1.1, Dezember 2026)

[English version](en.md)

BizPartnerCheck prüft Geschäftspartner von Bauunternehmen in einem Schritt gegen amtliche österreichische und
EU-Quellen und bewahrt jedes Ergebnis als Nachweis auf. Dieses Handbuch zeigt alle wichtigen Abläufe. Die
Screenshots zeigen Testdaten und wurden mit Release 1.0 aufgenommen; die in Release 1.1 neuen Seiten sind in
Worten beschrieben.

**Neu in Release 1.1:** die App auf Deutsch und Englisch, die Seite **Neue Prüfung** (Unternehmen nach Namen
suchen, erforderliche Gewerbeberechtigungen), Partner aus anderen EU-Ländern, Warnungen zu Personen auf der
BMF-Liste, ein finanzieller Risikoindikator, Notizen und Entscheidungen zu einer Prüfung, API-Tokens für
ERP-Software sowie Export und Löschung Ihrer Daten.

> **Hinweis zur Sprache:** Die App gibt es jetzt auf Deutsch und Englisch (Abschnitt 12). Die Screenshots zeigen
> noch die englische Oberfläche. Schaltflächen und Menüs stehen deshalb hier mit ihrem englischen Namen **fett**,
> bei neuen Seiten zusätzlich mit dem deutschen, z. B. **New Check** (**Neue Prüfung**).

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
14. [ERP-Software anbinden: API-Tokens (Organisations-Admins)](#14-erp-software-anbinden-api-tokens-organisations-admins)
15. [Fragen und Probleme](#15-fragen-und-probleme)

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
| **New Check** | Einen Partner in einem Schritt prüfen: per Nummer oder über die Suche nach dem Firmennamen ([Abschnitt 5](#5-partner-prüfen)) |
| **History** | Alle Prüfungen Ihrer Organisation |
| **Partners** | Partner anlegen, prüfen und verwalten |
| **API Tokens** | ERP- oder Buchhaltungssoftware anbinden (Organisations-Admins, [Abschnitt 14](#14-erp-software-anbinden-api-tokens-organisations-admins)) |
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

### New Check (Neue Prüfung): alles in einem Schritt

**New Check** im Menü prüft einen Partner, ohne ihn vorher anzulegen:

1. Geben Sie eine **VAT number** (UID-Nummer) oder **Company register number (FN)** ein. Eine Nummer genügt; ein
   Partner, den Ihre Organisation schon hat, wird über die Nummer gefunden, ein neuer wird angelegt.
2. Sie kennen die Nummern nicht? Geben Sie unter **Find the company by name** (**Unternehmen nach Namen suchen**)
   zumindest einen Teil des Namens ein und wählen Sie **Search register** (**Firmenbuch durchsuchen**). Das
   Firmenbuch zeigt die passenden Unternehmen. Ähnliche Namen sind häufig, deshalb wählen Sie das richtige
   Unternehmen immer selbst mit **Use this company** (**Dieses Unternehmen verwenden**). Gelöschte Unternehmen
   können nicht gewählt werden.
3. Optional: Wählen Sie unter **Required licences (optional)** (**Erforderliche Gewerbeberechtigungen**) die
   Gewerbe, die der Auftrag braucht (z. B. Baumeister, Elektrotechnik). Das Ergebnis zeigt dann für jedes
   Gewerbe, ob der Partner laut GISA eine aktive Berechtigung hat.
4. Wählen Sie **Run check** (**Prüfung starten**). Die Ergebnisseite öffnet sich und füllt sich, sobald die
   Quellen antworten.

### Partner aus anderen EU-Ländern

Ein Partner mit einer UID-Nummer aus einem anderen EU-Land (z. B. `DE123456789`) wird mit **VIES** und der
**BMF-Liste** geprüft. Die österreichischen Quellen (HFU, Firmenbuch, GISA) zeigen **Not applicable** (**Nicht
zutreffend**) mit dem Grund und machen das Ergebnis nicht gelb. Die Partnerseite zeigt das Land.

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

Unter den Karten der Quellen kann die Ergebnisseite mehr zeigen:

- **Erforderliche Gewerbeberechtigungen**: Wenn Sie für die Prüfung Gewerbe gewählt haben, ist jedes **Held**
  (vorhanden), **Missing** (fehlt) oder **Unknown** (unbekannt). Die Berechtigungen ändern die Ampel nicht: Eine
  fehlende wird hier und in der Zusammenfassung oben rot gezeigt, damit Sie entscheiden, ob der Auftrag
  vergeben werden kann. Eine eingeschränkte Berechtigung („eingeschränkt auf …") wird als **Unknown** gezeigt:
  Prüfen Sie selbst, ob sie die Arbeit abdeckt.
- **Warnungen zu Personen**: Ein Geschäftsführer oder eine andere Person aus dem Firmenbuch hat denselben Namen
  wie eine Person auf der BMF-Liste der Scheinunternehmen. Die Warnung lautet **Mögliche Übereinstimmung – bitte
  überprüfen**: Die Identität ist nicht bestätigt, weil nur der Name übereinstimmt. Vergleichen Sie Geburtsdatum
  und Adresse mit dem, was Sie wissen. Die Warnung ändert die Ampel nicht.
- **Finanzieller Risikoindikator**: Wenn Ihr Server eine Quelle für Jahresabschlüsse hat, wird der neueste
  Abschluss auf Anzeichen finanzieller Probleme geprüft (negatives oder geringes Eigenkapital, verspätete
  Einreichung). Er zeigt **Hinweise auf finanzielles Risiko**, **Keine Hinweise auf finanzielles Risiko** oder
  **Keine Daten** (kein Abschluss gefunden, das heißt nicht „kein Risiko"). Der Indikator dient nur zur
  Information und ändert die Ampel nicht.

### Notizen und Entscheidungen

Unter **Notes and decisions** (**Notizen und Entscheidungen**) einer abgeschlossenen Prüfung halten Prüfer und
Organisations-Admins fest, was entschieden wurde und warum, z. B. nach einem Telefonat mit dem Partner:

1. Schreiben Sie eine **Notiz**, wählen Sie eine **Entscheidung** (**Freigegeben**, **Abgelehnt**,
   **Zurückgestellt**) oder beides.
2. Wählen Sie **Add note** (**Notiz hinzufügen**).

Notizen zeigen, wer sie wann geschrieben hat. Sie können später nicht geändert oder gelöscht werden und dienen
deshalb wie die Prüfung selbst als Nachweis. Im PDF-Bericht stehen sie in einem eigenen Abschnitt; der
versiegelte Prüfdatensatz und sein Hash bleiben unverändert. Entscheidungen werden auch im
Sicherheitsprotokoll vermerkt. Reviewer können Notizen lesen, aber nicht schreiben.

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

- **Language** (**Sprache**): **Deutsch** oder **English** für die ganze App in diesem Browser. Ohne Auswahl gilt
  die Sprache Ihres Browsers. PDF-Berichte haben eine eigene Sprachwahl neben **Download PDF**.
- **Appearance** (Aussehen): **Light** (hell), **Dark** (dunkel) oder **System** (wie Ihr Gerät). Wird in diesem
  Browser gespeichert.
- **Video Guides**: die vier kurzen Einführungsvideos erneut ansehen.
- **Organization** (nur Organisations-Admins): Firmenname und **Own VAT Number** (eigene UID-Nummer). Mit Ihrer
  eigenen UID-Nummer liefert VIES bei jeder UID-Prüfung eine Abfragenummer (Konsultationsnummer), den amtlichen
  Nachweis, dass die Prüfung stattgefunden hat.

- **Data and retention** (**Daten und Aufbewahrung**, nur Organisations-Admins):
  - Prüfungen werden 7 Jahre aufbewahrt und danach automatisch gelöscht, mit Ergebnissen und Notizen.
  - **Export all checks** (**Alle Prüfungen exportieren**) lädt eine ZIP-Datei mit jeder Prüfung als JSON und CSV
    und dem PDF-Bericht jeder Prüfung herunter, in der gewählten **Sprache der Berichte**. Jede Prüfung behält
    ihren Hash und kann so später noch überprüft werden. Jeder Export wird im Sicherheitsprotokoll vermerkt.
  - **Delete organization** (**Organisation löschen**) löscht alle Partner, Prüfungen, Ergebnisse, Notizen,
    API-Tokens und das Sicherheitsprotokoll Ihrer Organisation sowie die Konten aller Benutzer, auch Ihres.
    Geben Sie zur Bestätigung den Namen der Organisation genau ein und wählen Sie **Organisation und alle Daten
    löschen**. Das kann nicht rückgängig gemacht werden: Exportieren Sie vorher die Prüfungen, falls Sie sie
    brauchen. Solange eine Prüfung läuft, ist das Löschen nicht möglich.

![Einstellungen](images/settings.png)

## 13. Rollen im Überblick

| | Reviewer (Leser) | Checker (Prüfer) | Organisations-Admin |
|---|:-:|:-:|:-:|
| Partner, Ergebnisse und History sehen | ✓ | ✓ | ✓ |
| Partner anlegen, bearbeiten, archivieren und prüfen | | ✓ | ✓ |
| Notizen und Entscheidungen zu einer Prüfung schreiben | | ✓ | ✓ |
| Benutzer einladen, Rollen ändern | | | ✓ |
| Sicherheitsprotokoll sehen, Organisationsdaten ändern | | | ✓ |
| API-Tokens erstellen und widerrufen, alle Prüfungen exportieren, Organisation löschen | | | ✓ |
| Einmalcode bei jeder Anmeldung | | | verpflichtend |

Sie sehen immer nur die Daten Ihrer eigenen Organisation.

## 14. ERP-Software anbinden: API-Tokens (Organisations-Admins)

Mit einem API-Token prüft Ihre ERP- oder Buchhaltungssoftware (z. B. SAP, BMD) Partner selbst über die
REST-API, ohne dass jemand die Web-App bedient. Öffnen Sie **API Tokens** (**API-Tokens**):

1. Geben Sie unter **Create token** (**Token erstellen**) einen **Namen** ein, den Sie wiedererkennen (z. B.
   „SAP Business One"), wählen Sie den **Zugriff** (**Prüfungen ausführen und Ergebnisse lesen** oder **Nur
   lesen**) und wie lange er **gültig** ist (bis zu 365 Tage).
2. Wählen Sie **Create token**. Client-ID und Secret werden **nur dieses eine Mal** gezeigt: Kopieren Sie sie
   (**Kopieren**) in die Einstellungen Ihrer Software. Geht das Secret verloren, widerrufen Sie den Token und
   erstellen einen neuen.
3. Ihre IT oder Ihr Softwareanbieter findet die technische Beschreibung in der API-Dokumentation (Adresse der
   App + `/api/v1/docs`) und im Entwicklerhandbuch.

Die Liste zeigt den Status jedes Tokens (**Active**, **Expired**, **Revoked**), wann er abläuft und wann er
zuletzt verwendet wurde. **Revoke** (**Widerrufen**) stoppt einen Token sofort. Prüfungen, die ein Token
gestartet hat, werden wie jede andere Prüfung in der History gespeichert. Jeder Token darf 60 Anfragen pro Minute
senden. Erstellen und Widerrufen von Tokens wird im Sicherheitsprotokoll vermerkt.

## 15. Fragen und Probleme

| Problem | Lösung |
|---|---|
| „Ungültiger Benutzername oder Passwort" trotz richtigem Passwort | Ihr Konto ist nach 5 Fehlversuchen gesperrt. Warten Sie 5 Minuten und versuchen Sie es erneut. |
| Der Einmalcode wird abgelehnt | Prüfen Sie, ob die Uhrzeit Ihres Handys automatisch gestellt wird. Jeder Code gilt nur einmal; warten Sie auf den nächsten. |
| Eine Quelle zeigt **Error** | Die Quelle hat nicht rechtzeitig geantwortet. Das Gesamtergebnis ist gelb. Wählen Sie später **Check Again**. |
| Die BMF-Liste zeigt ein Datum, das älter als ein Tag ist | Die Liste konnte nicht aktualisiert werden. Das Ergebnis weist darauf hin; informieren Sie die Person, die BizPartnerCheck betreibt. |
| Firmenbuch oder GISA zeigen **Not checked** | Der Partner hat keine FN-Nummer (mit **Edit** ergänzen), oder diese Quellen sind auf Ihrem Server nicht eingerichtet. |
| Ich sehe **Users** oder **Security Log** nicht | Diese Seiten sind nur für Organisations-Admins. |
| Ich kann keine Partner anlegen oder prüfen | Ihre Rolle ist Reviewer. Bitten Sie einen Organisations-Admin um die Rolle Checker. |
| **Search register** findet nichts oder zu viele Unternehmen | Geben Sie mehr vom genauen Firmennamen ein oder stattdessen die UID- oder FN-Nummer. |
| HFU, Firmenbuch und GISA zeigen **Not applicable** | Die UID-Nummer des Partners ist aus einem anderen EU-Land; diese österreichischen Quellen gelten nicht. |
| Eine erforderliche Berechtigung zeigt **Unknown** | GISA hat nicht geantwortet, der Partner hat keine FN-Nummer, oder die Berechtigung ist eingeschränkt. Prüfen Sie die Berechtigung selbst. |
| **Warnungen zu Personen** zeigt einen bekannten Namen | Es ist nur eine Übereinstimmung des Namens. Vergleichen Sie Geburtsdatum und Adresse; ist es eine andere Person, schreiben Sie eine Notiz. |
| Unsere ERP-Software erhält „429 Too Many Requests" | Der Token hat mehr als 60 Anfragen pro Minute gesendet. Die Software soll die in `Retry-After` genannten Sekunden warten. |
| Ein API-Token funktioniert nicht mehr | Er ist abgelaufen oder wurde widerrufen. Sehen Sie unter **API Tokens** nach und erstellen Sie einen neuen. |
