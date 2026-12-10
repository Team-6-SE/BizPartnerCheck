# Legal texts and disclaimer (S9.4)

## Pages

Three public pages in the web app, in German and English, readable without an account:

| Page | Path | Content |
|---|---|---|
| Imprint | `/imprint` | Operator and media owner, contact, purpose (§ 5 ECG, § 25 MedienG) |
| Privacy notice | `/privacy` | Controller, purposes, legal basis, data categories, sources, recipients, retention, cookies, rights, complaint to the Datenschutzbehörde |
| Terms of use | `/terms` | Service, results are information only, accounts, permitted use, liability, applicable law |

- **Texts:** `frontend/src/i18n/en/legal.ts` and `de/legal.ts`. Each section has a `title`, paragraphs (`text`) and/or a
  bullet list (`list`); the page (`pages/LegalPage.tsx`) shows them in the order written. A new section or paragraph
  only needs new keys in both files; the translation check fails if German is missing.
- **Operator:** name, institution and address are `legal.operator` (they differ by language); the contact e-mail and
  the date of the texts are in `frontend/src/legal/operator.ts`. Change `LEGAL_TEXTS_UPDATED` with every change to the
  texts.
- **Privacy notice and data:** the data categories and retention periods follow
  [data-retention.md](data-retention.md) ("Personal data we store"). Change both together.

## Links on every page

`components/legal-links.tsx` is in the footer of:

- the app (`layouts/AppLayout.tsx`), so every page after sign-in,
- the landing page,
- sign-in, registration and the sign-in state screens (`components/full-page-message.tsx`),
- the legal pages themselves.

Keycloak's sign-in pages get the same links from `infra/keycloak/themes/bizpartnercheck/login/resources/js/legal-links.js`.
The links point to the web app, whose address is taken from the `redirect_uri` of the sign-in request. It is only
remembered when Keycloak shows the sign-in form, because Keycloak has accepted the `redirect_uri` for the client by
then; an error page with a foreign `redirect_uri` never changes the links. Later pages (one-time code, password reset
from an e-mail) reuse the remembered address.

## One disclaimer (T9.4.3)

| Where | Source |
|---|---|
| Result screen, partner page | `overall.disclaimer` in the API answer, fallback `overall.disclaimer` in the web app's texts |
| PDF report | `DISCLAIMER` (English) and, for German reports, `translate(DISCLAIMER, "de")` |
| API documentation (`/api/v1/docs`, `/api/v1/openapi.json`) | `info.description`, English and German |
| Terms of use | `{{disclaimer}}` = `overall.disclaimer` |

The English text is `DISCLAIMER` in `backend/app/checks/overall.py`, the German one its entry in `app/i18n/de.py`.
`backend/tests/test_legal.py` fails if the web app's texts, the PDF or the API documentation say anything else.

## Tests

- `backend/tests/test_legal.py`: the same disclaimer in the web app (EN and DE), the PDF and the API documentation.
- `frontend/src/legal/legal.test.ts`: every section has a title and content in both languages, a contact e-mail is
  set, the privacy notice has purposes, data categories, retention and rights, and the terms show the result
  disclaimer.

The texts were written for this project, not checked by a lawyer.
