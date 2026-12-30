# Pricing proposal (SCRUM-255, S10.4)

**Status: proposal for the team to decide.** Three models with the reasons for and against. The numbers are a
starting point for the discussion, not a market study.

## 1. What the price is based on

**Our costs** ([handover.md](handover.md), section 3): one server for many customers costs about €10–30 a month,
plus about 1–2 hours of work a month. The official sources are free. So almost all of the price is margin and
pays for support, updates and further development.

**The customer's gain** (assumptions, to be checked with customers):

| | Value |
|---|---|
| Time for one manual check of five sources | about 15 minutes |
| Cost of that time (office staff, about €40 an hour with overheads) | about €10 per check |
| Time with BizPartnerCheck | under 1 minute |
| Risk without the HFU check | the client can be liable for the subcontractor's unpaid social security contributions and wage taxes, up to the share of each payment the law names |

A company with 20 checks a month spends about 5 hours (€200) on manual checks. A price clearly below that is
easy to justify; the liability risk is the stronger argument but harder to put into numbers.

## 2. Options

### Option A: monthly plans per organization (recommended)

| Plan | Price (excl. VAT) | Includes |
|---|---|---|
| Starter | €29 a month | 3 users, 50 checks a month, PDF reports, history |
| Business | €79 a month | 10 users, 500 checks a month, API tokens, export, risk hints |
| Enterprise | from €249 a month | unlimited users and checks, own server or on-premise, support contract |

Extra checks above the plan: €0.50 each. Yearly payment: 2 months free. 30-day free trial with the fake
sources or real sources and a limited number of checks.

- **For:** predictable income; easy to understand; matches how the app is built (organizations, roles, API
  tokens); the plans separate small firms from large ones.
- **Against:** a small firm with 5 checks a month may find €29 too much; limits need counting in the app (a
  small story: count runs per organization and month).

### Option B: pay per check

€1.50 per check, at least €10 a month; no limit on users. Price drops to €1 from 200 checks a month.

- **For:** fair for small and irregular users; easy to start; the customer sees the price next to the time
  saved (€1.50 instead of about €10).
- **Against:** income goes up and down with the construction season; customers may check less to save money,
  which is the opposite of what the product is for; needs invoicing by usage.

### Option C: licence for the customer's own server

One-time €2,500 per installation, then €600 a year for updates and support. The customer runs it
([installation-guide.md](installation-guide.md), [handover.md](handover.md)).

- **For:** fits large companies and tax advisers who must keep data in-house; little operating work for us.
- **Against:** few customers; the customer needs IT staff; needs a software licence contract for our code
  (we have none yet, [handover.md](handover.md), section 4).

## 3. Recommendation

Start with **Option A** for hosted customers and offer **Option C** as the Enterprise variant on request. Use a
free trial to get the first customers and to run the usability test at the same time. Check the numbers with
3–5 construction companies before publishing prices.

## 4. Before charging money

- Decide the licence for our own code and the terms of use (AGB) with a lawyer.
- Business registration and invoicing (VAT, invoices that meet Austrian requirements).
- Count checks per organization and month (Option A or B).
- The open points in [handover.md](handover.md), section 5, especially the external penetration test.

## Team decision

Decided on: ____________ Option: ____ Prices: ______________________ Who: ______________________
