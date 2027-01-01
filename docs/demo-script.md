# Demo script (SCRUM-254, S10.4)

A 10-minute demo of BizPartnerCheck for a construction company, e.g. a final presentation or a first meeting
with a customer. One person speaks and one person clicks. Everything runs on staging with test data, so
nothing depends on the official sources answering on the day.

- Product summary for the audience: [product-overview.md](product-overview.md)
- How the app is used: [user guide (English)](user-guide/en.md) · [Benutzerhandbuch (Deutsch)](user-guide/de.md)

## 1. Prepare (once, about 20 minutes, at least a day before)

**1.1 Staging with the fake sources.** Set the server up with `setup-staging.sh` ([deployment.md](deployment.md),
"Staging in one go"). It turns on the fake sources and the sample annual accounts, so every answer is marked "fake"
in the result and the demo does not depend on VIES or the BMF website being up. On a server set up by hand, put this
into `deploy.env` and run `dc up -d` ([installation-guide.md](installation-guide.md), section 3):

```env
VIES_ADAPTER=fake-ok
BMF_ADAPTER=fake-ok
HFU_ADAPTER=fake-ok
FIRMENBUCH_ADAPTER=fake-ok
GISA_ADAPTER=fake-ok
FINANCIALS_SOURCE=fake
```

**1.2 A demo organization.** Register a new organization on staging, e.g. "Demo Bau GmbH", with a team e-mail
address that everyone presenting can read. Set up the authenticator app on the presenter's phone. Under
**Settings → Organization**, enter an **Own VAT Number** (e.g. `ATU99999999`): with the
real HFU source (`HFU_ADAPTER` empty) every Austrian check stays yellow without it. The fake source answers anyway.

**1.3 Two more users** under **Users**: a Checker and a Reviewer (real addresses of team members), to show the
roles.

**1.4 Demo data.** Under **API Tokens**, create a token "Demo seed" with **Run checks and read results**,
valid 7 days. Then, on any computer with Python 3.10 or newer:

```bash
cd backend/examples
export BPC_BASE_URL=https://<staging domain>
export BPC_TOKEN_URL=<token URL shown with the token>
export BPC_CLIENT_ID=<client ID>
export BPC_CLIENT_SECRET=<secret>
python seed_demo.py
```

(PowerShell: `$env:BPC_BASE_URL="https://..."` and so on, then `python seed_demo.py`.)

The script adds five partners with one check each, and a note on two of them. Running it again changes
nothing. Expected result with the settings above:

| Partner | Traffic light | Shows |
|---|---|---|
| Muster Bau GmbH | Green | All five sources fine, Baumeister licence **Held**, **No signs of financial risk**, note **Approved** |
| Fassadenbau Huber GmbH | Green | Dachdecker licence **Missing**, negative equity (**Signs of financial risk**), note **On hold** |
| Elektro Gruber GmbH | Green | Elektrotechnik licence **Missing**, equity ratio 5.2 %, statement filed late |
| Trockenbau Novak GmbH | Green | Annual statement overdue (last one 2023) |
| Rheinland Gerüstbau GmbH | Green | German partner: VIES and BMF only, the Austrian sources **Not applicable** |

Missing licences and the financial indicator are shown next to the traffic light, they don't change it
(decided with the team, see [required-licences.md](required-licences.md)). That is a good point to make in the
demo: the light is about the official registers, the rest is information for the decision.

After the seed, **revoke** the "Demo seed" token. Then open each result page once, to be sure it loads.

**1.5 The day before:** sign in once with each demo user, run one check, download one PDF. Have the
[video guides](video-guides.md) ready in case the network fails.

## 2. The demo (10 minutes)

| Time | Show | Say |
|---|---|---|
| 0:00 | Landing page | "Construction companies in Austria are liable for their subcontractors: wages, social security, fake companies. Today someone checks five websites by hand for every partner, and the proof is a screenshot in a folder." |
| 0:45 | Sign in with password and authenticator code | "Admins always use a second factor. Everything runs on our own server in the EU." |
| 1:15 | **Dashboard**, then **Partners** | "These are our partners. Each one was checked against all official sources in one step." |
| 1:45 | **New Check**: type "Muster Bau", **Search register**, **Use this company**, choose **Baumeister**, **Run check** | "You don't need the numbers. Find the company by name, say which licence the job needs, and start." |
| 2:30 | The result fills in, source by source | "VIES, BMF list of fake companies, HFU list, Firmenbuch, GISA. A few seconds instead of a quarter of an hour." |
| 3:30 | Read one card, the lock line, **Download PDF** (Deutsch) | "Every result is sealed with a hash. Nobody can change it later, not even an admin. The PDF is the proof for the tax office or the ÖGK." |
| 4:30 | Open **Fassadenbau Huber**: licence **Missing**, **Signs of financial risk**, the note **On hold** | "The light is green, but the roofing licence is missing and the equity is negative. Here a colleague wrote down what was decided and why." |
| 5:45 | **Rheinland Gerüstbau** (DE) | "Partners from other EU countries are checked too. The Austrian sources say clearly that they don't apply." |
| 6:30 | **History** with filters | "Every check of the company, searchable. Useful when the auditor comes." |
| 7:15 | **Users**, then **Security Log** | "Three roles. The reviewer, e.g. accounting, can read but not change anything. Every sign-in, export and decision is logged." |
| 8:00 | **API Tokens** and the API docs (`/api/v1/docs`) | "ERP software such as SAP or BMD can check partners by itself, e.g. before every payment." |
| 8:45 | **Settings**: language switch to Deutsch, **Data and retention** | "German and English. Checks are kept for seven years; a customer can export everything or delete everything." |
| 9:30 | Back to the dashboard | "One step, proof that cannot be changed, and it fits into the tools you already have. Questions?" |

## 3. If something goes wrong

| Problem | What to do |
|---|---|
| Sign-in e-mail or code does not arrive | Use the already signed-in second browser window (prepare one). |
| A check stays yellow because of HFU | The real HFU source is on and the organization has no **Own VAT Number** (step 1.2). Show an existing result instead. |
| Staging is not reachable | Play the [video guides](video-guides.md) and show the PDF downloaded the day before. |
| Someone asks whether the data is real | "In the demo the sources are simulated and marked 'fake'. On a customer's server the real registers are asked." |

## 4. Questions people ask

- **What does it cost?** See [pricing.md](pricing.md) (proposal, not decided yet).
- **Is a green light a guarantee?** No. It shows what the official sources said at that moment. The decision
  stays with the company; the result is the proof that it checked.
- **Where is the data?** On the customer's own server or ours, in the EU. No data is sent anywhere except the
  questions to the official sources.
- **Do Firmenbuch and GISA cost money?** No, both are free, but each needs a key: the Firmenbuch an API token from
  JustizOnline after an approved application, GISA a personal key that is renewed every year. Without them the
  check leaves these two sources out and says so.
