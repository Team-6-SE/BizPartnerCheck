# BizPartnerCheck user guide (Release 1.0)

[Deutsche Version](de.md)

BizPartnerCheck checks business partners of construction companies against official Austrian and EU sources in
one step and keeps every result as proof. This guide shows every main task. The screenshots use test data.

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
14. [Questions and problems](#14-questions-and-problems)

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
| **New Check** | Preview of the one-step check form (coming in a later release; use **Partners** for now) |
| **History** | All check runs of your organization |
| **Partners** | Add, check and manage partners |
| **API Tokens** | Connect ERP or accounting software (coming in a later release) |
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

- **Appearance**: **Light**, **Dark** or **System** (like your device). Saved in this browser.
- **Video Guides**: watch the four short introduction videos again.
- **Organization** (organization admins only): the company name, and **Own VAT Number**. With your own VAT number,
  VIES returns a consultation number with every VAT check, which is official proof that the check happened.

![Settings](images/settings.png)

## 13. Roles at a glance

| | Reviewer | Checker | Organization admin |
|---|:-:|:-:|:-:|
| See partners, results and history | ✓ | ✓ | ✓ |
| Add, edit, archive and check partners | | ✓ | ✓ |
| Invite users, change roles | | | ✓ |
| See the security log, change organization settings | | | ✓ |
| One-time code at every sign-in | | | required |

You only ever see the data of your own organization.

## 14. Questions and problems

| Problem | Solution |
|---|---|
| "Invalid username or password" with the right password | Your account is locked after 5 wrong attempts. Wait 5 minutes and try again. |
| The one-time code is refused | Check that the time on your phone is set automatically. Each code works only once; wait for the next one. |
| A source shows **Error** | The source did not answer in time. The overall result is yellow. Choose **Check Again** later. |
| The BMF list shows a date older than one day | The list could not be updated. The result says so; tell the person who runs BizPartnerCheck. |
| Firmenbuch or GISA show **Not checked** | The partner has no FN number (add it with **Edit**), or these sources are not set up on your server. |
| I can't see **Users** or **Security Log** | These pages are for organization admins only. |
| I can't add or check partners | Your role is Reviewer. Ask an organization admin for the Checker role. |
