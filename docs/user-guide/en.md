# BizPartnerCheck user guide (Release 1.1, December 2026)

[Deutsche Version](de.md)

BizPartnerCheck checks business partners of construction companies against official Austrian and EU sources in
one step and keeps every result as proof. This guide shows every main task. The screenshots use test data and
were taken with Release 1.0; pages added in Release 1.1 are described in words.

**New in Release 1.1:** the app in German and English, the **New Check** page (find a company by name, required
licences), partners from other EU countries, warnings about persons on the BMF list, a financial risk indicator,
notes and decisions on a check, API tokens for ERP software, and export and deletion of your data.

**Contents**

1. [Register your company](#1-register-your-company)
2. [Sign in](#2-sign-in)
3. [The dashboard](#3-the-dashboard)
4. [Add a partner](#4-add-a-partner)
5. [Check a partner](#5-check-a-partner)
6. [Read the result](#6-read-the-result)
7. [The partner page](#7-the-partner-page)
8. [Find old checks: History](#8-find-old-checks-history)
9. [Edit, archive and restore partners](#9-edit-archive-and-restore-partners)
10. [Manage users (organization admins)](#10-manage-users-organization-admins)
11. [Security log (organization admins)](#11-security-log-organization-admins)
12. [Settings](#12-settings)
13. [Roles at a glance](#13-roles-at-a-glance)
14. [Connect ERP software: API tokens (organization admins)](#14-connect-erp-software-api-tokens-organization-admins)
15. [Questions and problems](#15-questions-and-problems)

---

## 1. Register your company

You need this only once per company. If a colleague has already invited you, go to [Sign in](#2-sign-in).

1. Open the BizPartnerCheck address and choose **Register your company**.
2. Choose **English** or **Deutsch** at the top. The sign-in pages use the same language later.
3. Enter the company name, your name and your e-mail address. The company's VAT number is optional.
4. Choose **Create Account**. You get an e-mail. Open the link, confirm your address and set a password.

![Registration form](images/register.png)

You are now the **organization admin** of your company and can invite colleagues (section 10).

## 2. Sign in

Enter your e-mail address and password and choose **Sign In**. **Forgot Password?** sends you an e-mail with a
link to set a new one.

![Sign-in page](images/sign-in.png)

**Organization admins** also confirm every sign-in with a one-time code. At your first sign-in you set up an
authenticator app (for example Microsoft Authenticator or Google Authenticator):

1. Install the app on your phone.
2. Scan the QR code with the app.
3. Enter the 6-digit code from the app, give the device a name (e.g. "Work phone") and choose **Submit**.

![Setting up the authenticator app](images/authenticator-setup.png)

From then on, enter the current code from the app after your password. Lost your phone? Ask the person who runs
BizPartnerCheck for your company to reset it.

For your safety:

- After **5 wrong passwords** your account is locked for a few minutes.
- After **30 minutes** without activity you are signed out automatically.
- Sign out with your name at the bottom left → **Sign Out**.

On your first visit, a window with four short **video guides** opens. Close it with **×**; you can watch the videos
again at any time under **Settings**.

## 3. The dashboard

The dashboard is the start page after sign-in. It shows how many partners your organization has and leads to
**Partners**. The menu on the left leads to every page:

| Menu | What you find there |
|---|---|
| **Dashboard** | Start page |
| **New Check** | Check a partner in one step: by number or by finding the company by name ([section 5](#5-check-a-partner)) |
| **History** | All check runs of your organization |
| **Partners** | Add, check and manage partners |
| **API Tokens** | Connect ERP or accounting software (organization admins, [section 14](#14-connect-erp-software-api-tokens-organization-admins)) |
| **Users** | Invite colleagues and give them roles (organization admins) |
| **Settings** | Look of the app, video guides, details of your organization |
| **Organizations** | Customer organizations (platform administrators only, see the installation guide) |

![Dashboard](images/dashboard.png)

## 4. Add a partner

1. Open **Partners**.
2. In **Add Partner**, enter at least one number:
   - **VAT number**: country code and number, e.g. `ATU12345678` or `DE123456789`.
   - **Company register number (FN)**: the Austrian Firmenbuch number, e.g. `123456a`.
   With an FN, the Firmenbuch and GISA (business licences) are checked too, so enter it whenever you can.
3. **Company name** is optional and helps you find the partner later.
4. Choose **Add Partner**.

![Adding a partner](images/partners-add.png)

The numbers are checked for the right format before they are saved. A partner can exist only once per
organization: if the number is already used, the form tells you.

## 5. Check a partner

In the partner list, choose **Check** next to the partner (later **Check Again**). After a few seconds, each
column shows what the source said:

| Column | Source | What it tells you |
|---|---|---|
| **VIES result** | EU Commission | Is the VAT number valid? Shows the registered name and address. |
| **BMF list** | Austrian Ministry of Finance | Is the partner on the list of fake companies (Scheinunternehmen)? |
| **HFU list** | ÖGK | Is the partner on the HFU list? If yes, you don't have to withhold 25 % of payments for contractor liability (Auftraggeberhaftung). |
| **Firmenbuch** | Austrian company register | Is the company registered, or deleted, insolvent or in liquidation? |
| **GISA** | Austrian business licence register | Does the partner hold an active business licence? |

Next to **Check Again**, the **overall result** appears: Green, Yellow or Red. Select it to open the full result.

![Partner list after checks](images/partners-list.png)

Every check is stored with date, time and the answer of each source. A new check never overwrites an old one.

### New Check: everything in one step

**New Check** in the menu checks a partner without adding it first:

1. Enter a **VAT number** or a **Company register number (FN)**. One number is enough; a partner your
   organization already has is found by its number, a new one is added.
2. Don't know the numbers? Under **Find the company by name**, type at least part of the name and choose
   **Search register**. The Firmenbuch shows the matching companies. Similar names are common, so you always
   choose the right one yourself with **Use this company**. Deleted companies cannot be chosen.
3. Optional: under **Required licences (optional)**, choose the trades the job needs (e.g. Baumeister,
   Elektrotechnik). The result then shows for each trade whether the partner holds an active licence in GISA.
4. Choose **Run check**. The result page opens and fills in as the sources answer.

### Partners from other EU countries

A partner with a VAT number from another EU country (e.g. `DE123456789`) is checked with **VIES** and the
**BMF list**. The Austrian sources (HFU, Firmenbuch, GISA) show **Not applicable**, with the reason, and don't
make the result yellow. The partner page shows the country.

## 6. Read the result

The result page shows who checked the partner and when, the overall result at the top and a card for each source
below it. **Partner history** lists all checks of this partner, **Back to partner** opens the partner page and
**Check again** starts a new check. The line with the lock says that this result is stored and can never be
changed, also not by an admin.

**Download PDF** saves a proof report of this check, in English or German (choose the language next to the
button). The report is made from the stored, sealed record and shows its fingerprint (hash), so you can file it
or give it to an auditor. Every download is noted in the security log.

![Check result](images/check-result.png)

| Overall result | Meaning | What to do |
|---|---|---|
| **Green: no problems found** | Every source answered and found nothing wrong. | You can continue as usual. |
| **Yellow: please review** | Something could not be confirmed: a source did not answer, information is missing, or a possible match needs a person to look (e.g. a match by name only). | Read the yellow cards. Check again later or check the point yourself. |
| **Red: problem found** | At least one source found a problem, e.g. invalid VAT number, partner on the BMF list, no active licence. | Read the red cards and clarify the problem before you order work or pay. |

Each card says in plain words what the source said, when it was asked (**Retrieved**) and how fresh the data is
(**Data age**). **Not checked** means the source was not set up on your server (Firmenbuch or GISA without key)
or does not apply to this partner.

The result is information only. It shows what the official sources said at the time of the check. The decision
whether to work with a partner stays with you.

Below the source cards, the result page can show more:

- **Required licences**: if you chose trades for the check, each one is **Held**, **Missing** or **Unknown**.
  The licences don't change the traffic light: a missing one is shown in red here and in the summary at the
  top, so you decide whether the job can go ahead. A licence restricted to part of a trade
  ("eingeschränkt auf …") is shown as **Unknown**: check yourself whether it covers the work.
- **Person warnings**: a managing director or other person from the Firmenbuch has the same name as a person on
  the BMF list of fake companies. It says **Possible match — please review**: the identity is not confirmed,
  because only the name matches. Compare the date of birth and address shown with what you know. The warning
  does not change the traffic light.
- **Financial risk indicator**: if your server has a source for annual accounts, the latest accounts are checked
  for signs of financial trouble (negative or low equity, late filing). It shows **Signs of financial risk**,
  **No signs of financial risk** or **No data** (no accounts found, which is not the same as "no risk"). The
  indicator is information only and does not change the traffic light.

### Notes and decisions

Under **Notes and decisions** on a finished check, checkers and organization admins write down what was decided
and why, e.g. after a phone call with the partner:

1. Write a **Note**, choose a **Decision** (**Approved**, **Rejected**, **On hold**) or both.
2. Choose **Add note**.

Notes show who wrote them and when. They cannot be changed or deleted later, so they serve as a record like the
check itself. They are printed in the PDF report in their own section; the sealed check record and its hash stay
unchanged. Decisions are also noted in the security log. Reviewers can read notes but not write them.

## 7. The partner page

In the partner list, choose **View details** to open everything about one partner:

- **Company information**: numbers, status, when the partner was added and changed.
- **Latest results**: the newest answer of each source, with details such as the managing directors from the
  Firmenbuch or all business licences from GISA.
- **Check again**: runs a new check from here.
- **Check history**: every stored check of this partner, newest first.

![Partner page](images/partner-page.png)

## 8. Find old checks: History

**History** lists all check runs of your organization, newest first, 20 per page. Filter by partner name,
VAT or FN number, date range (**From**, **To**), **Overall result** and **Checked by**. "Incomplete" below a
result means that not every source answered in time.

![History](images/history.png)

Choose **Open** to see the stored result exactly as it was at the time of the check (the result page from
[section 6](#6-read-the-result)). Stored check runs cannot be changed by anyone, so they serve as proof that you
checked the partner. Runs of archived partners stay in the history.

## 9. Edit, archive and restore partners

In the partner list:

- **Edit** changes the company name or adds a missing VAT or FN number. Stored check results stay as they were;
  run **Check Again** to ask the sources about the new number.
- **Archive** hides a partner you no longer work with. Its checks are kept. Archived partners cannot be checked.
- **Archived Partners** shows the archived partners; **Restore** brings one back to the list.

Use the search field to find partners by name, VAT or FN number, and sort by date added, name or number.

## 10. Manage users (organization admins)

Open **Users**.

**Invite a colleague**: enter name and e-mail, choose a role (see section 13) and choose **Invite user**. The
colleague gets an e-mail and sets a password; the link is valid for seven days. You can send it again from the
list until the e-mail is confirmed.

![Users](images/users.png)

**Change a member**: choose another role and **Save role**; **Deactivate** blocks sign-in but keeps the account;
**Remove** deletes it. The last active organization admin cannot be removed or demoted, so your organization is
never without an admin.

## 11. Security log (organization admins)

**Security Log** shows who signed in or failed to, who changed users and roles, and who exported data, with time
and IP address. Filter by **Event** and date. **Export CSV** downloads the entries shown (the export itself is
logged too).

![Security log](images/security-log.png)

**Manage two-factor sign-in** opens your account page, where you can also add a second authenticator app.

## 12. Settings

- **Language**: **English** or **Deutsch** for the whole app in this browser. Without a choice, your browser's
  language is used. PDF reports have their own language choice next to **Download PDF**.
- **Appearance**: **Light**, **Dark** or **System** (like your device). Saved in this browser.
- **Video Guides**: watch the four short introduction videos again.
- **Organization** (organization admins only): the company name, and **Own VAT Number**. With your own VAT number,
  VIES returns a consultation number with every VAT check, which is official proof that the check happened.

- **Data and retention** (organization admins only):
  - Checks are kept for 7 years and then deleted automatically, with their results and notes.
  - **Export all checks** downloads one ZIP file with every check as JSON and CSV and the PDF report of each
    check, in the **Language of the reports** you choose. Each check keeps its hash, so it can still be verified
    later. Every export is noted in the security log.
  - **Delete organization** deletes all partners, checks, results, notes, API tokens and the security log of
    your organization, and the accounts of all its users, including yours. Type the organization name exactly
    to confirm, then choose **Delete organization and all data**. This cannot be undone: export the checks
    first if you need them. It is not possible while a check is still running.

![Settings](images/settings.png)

## 13. Roles at a glance

| | Reviewer | Checker | Organization admin |
|---|:-:|:-:|:-:|
| See partners, results and history | ✓ | ✓ | ✓ |
| Add, edit, archive and check partners | | ✓ | ✓ |
| Write notes and decisions on a check | | ✓ | ✓ |
| Invite users, change roles | | | ✓ |
| See the security log, change organization settings | | | ✓ |
| Create and revoke API tokens, export all checks, delete the organization | | | ✓ |
| One-time code at every sign-in | | | required |

You only ever see the data of your own organization.

## 14. Connect ERP software: API tokens (organization admins)

With an API token, your ERP or accounting software (e.g. SAP, BMD) checks partners by itself through the REST
API, without anyone using the web app. Open **API Tokens**:

1. Under **Create token**, give it a **Name** you will recognize (e.g. "SAP Business One"), choose the
   **Access** (**Run checks and read results**, or **Read only**) and how long it is **Valid for** (up to
   365 days).
2. Choose **Create token**. The client ID and secret are shown **only this once**: copy them (**Copy**) into
   your software's settings. If the secret is lost, revoke the token and create a new one.
3. Your IT or software provider finds the technical description in the API documentation (address of the app +
   `/api/v1/docs`) and in the developer guide.

The list shows each token's status (**Active**, **Expired**, **Revoked**), when it expires and when it was last
used. **Revoke** stops a token at once. Checks started by a token are stored in the history like any other check.
Each token may send 60 requests per minute. Creating and revoking tokens is noted in the security log.

## 15. Questions and problems

| Problem | Solution |
|---|---|
| "Invalid username or password" with the right password | Your account is locked after 5 wrong attempts. Wait 5 minutes and try again. |
| The one-time code is refused | Check that the time on your phone is set automatically. Each code works only once; wait for the next one. |
| A source shows **Error** | The source did not answer in time. The overall result is yellow. Choose **Check Again** later. |
| The BMF list shows a date older than one day | The list could not be updated. The result says so; tell the person who runs BizPartnerCheck. |
| Firmenbuch or GISA show **Not checked** | The partner has no FN number (add it with **Edit**), or these sources are not set up on your server. |
| I can't see **Users** or **Security Log** | These pages are for organization admins only. |
| I can't add or check partners | Your role is Reviewer. Ask an organization admin for the Checker role. |
| **Search register** finds nothing or too many companies | Type more of the exact company name, or enter the VAT or FN number instead. |
| HFU, Firmenbuch and GISA show **Not applicable** | The partner's VAT number is from another EU country; these Austrian sources do not apply. |
| A required licence shows **Unknown** | GISA did not answer, the partner has no FN number, or the licence is restricted. Check the licence yourself. |
| **Person warnings** shows a name I know | It is a match by name only. Compare date of birth and address; if it is another person, write a note. |
| Our ERP gets "429 Too Many Requests" | The token sent more than 60 requests in a minute. The software should wait the seconds given in `Retry-After`. |
| An API token stopped working | It expired or was revoked. Look at **API Tokens** and create a new one. |
