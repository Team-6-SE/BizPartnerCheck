# BizPartnerCheck: product overview (SCRUM-255, S10.4)

One page for customers, partners and the final presentation. Technical details are in the other documents;
this page says what the product does and why it matters.

## The problem

An Austrian construction company works with many subcontractors. Before it hires or pays one, it should know:

- Is the VAT number valid? (EU VIES)
- Is the company on the BMF list of fake companies (Scheinunternehmen)?
- Is it on the HFU list? If not, the client is liable for the subcontractor's unpaid social security
  contributions and wage taxes and has to hold back part of every payment (Auftraggeberhaftung, §§ 67a ff. ASVG,
  § 82a EStG).
- Is the company registered and active, not insolvent or in liquidation? (Firmenbuch)
- Does it hold the trade licence the job needs? (GISA)

Today someone opens five websites for every partner, copies the answers into a spreadsheet and keeps
screenshots as proof. It takes about a quarter of an hour, is easy to forget and hard to prove later.

## The solution

BizPartnerCheck asks all five official sources in **one step** and keeps the answer as **proof that cannot be
changed**.

| What | How it helps |
|---|---|
| One check, five sources | VIES, BMF list, HFU list, Firmenbuch, GISA in a few seconds instead of a quarter of an hour |
| Clear traffic light | Green, yellow or red, with a plain explanation per source; "could not check" is never shown as green |
| Sealed evidence | Every result is stored with a hash; nobody can change it, not even an admin. PDF report in German or English |
| Find by name | No numbers needed: search the Firmenbuch by company name and pick the right one |
| Risk hints | Required trade licences held or missing, persons on the BMF list, financial warning signs from the annual accounts |
| Notes and decisions | Who decided what and why, next to the evidence |
| Team and roles | Admin, checker, read-only reviewer; two-factor sign-in for admins; security log of every sign-in and export |
| ERP connection | REST API with API tokens, so SAP, BMD and others can check a partner before every payment |
| EU partners | VAT numbers from all EU countries; Austrian-only sources say clearly that they don't apply |
| Data under control | Hosted in the EU or on the customer's own server; 7-year retention; export or delete everything |

## Who it is for

- **Construction companies** with subcontractors: purchasing, site management, accounting.
- **General contractors and developers** with many partners per project.
- **Tax advisers and accountants** who check partners for several clients.

## Status

Release 1.1, December 2026: all features above are built and tested (more than 1,400 automated tests, a
security review with all critical findings fixed, WCAG 2.1 AA accessibility checks). Runs on one small server
for about €10–30 a month ([handover.md](handover.md)).

Not yet: a real source for annual accounts (the financial indicator uses sample data), a test of the Firmenbuch
name search with the real key, an external penetration test and a usability test with customers
([handover.md](handover.md), section 5).

## Learn more

- Demo: [demo-script.md](demo-script.md)
- Pricing proposal: [pricing.md](pricing.md)
- User guide: [English](user-guide/en.md) · [Deutsch](user-guide/de.md)
- Team: Team 6, Software Engineering, IMC Krems, 2026/27
