/**
 * Imprint, privacy notice and terms of use (S9.4). Public pages, linked in the footer of every page.
 *
 * Each section has a title, paragraphs (`text`) and/or a bullet list (`list`); the pages show the
 * keys in the order written here. {{operator}}, {{address}} and {{institution}} are `operator`
 * below, {{email}} comes from src/legal/operator.ts; {{disclaimer}} is overall.disclaimer, so it is the same text as on
 * the result screen, in the PDF and in the API documentation (T9.4.3).
 */
export const legal = {
  links: {
    label: 'Legal information',
    imprint: 'Imprint',
    privacy: 'Privacy notice',
    terms: 'Terms of use',
  },
  operator: {
    name: 'BizPartnerCheck, Team 6',
    institution: 'IMC Krems University of Applied Sciences',
    address: 'Piaristengasse 1, 3500 Krems an der Donau, Austria',
  },
  page: {
    home: 'BizPartnerCheck home page',
    back: 'Back to BizPartnerCheck',
    updated: 'Last updated: {{date}}',
  },
  imprint: {
    title: 'Imprint',
    intro: 'Information under § 5 of the Austrian E-Commerce Act (ECG) and § 25 of the Austrian Media Act (MedienG).',
    sections: {
      operator: {
        title: 'Operator and media owner',
        text: {
          name: '{{operator}}',
          address: '{{address}}',
        },
      },
      contact: {
        title: 'Contact',
        text: {
          email: 'E-mail: {{email}}',
        },
      },
      purpose: {
        title: 'About this service',
        text: {
          project:
            'BizPartnerCheck is a student project at {{institution}}. It checks business partners against official registers and lists: VIES, the BMF list of fake companies, the HFU list, the Firmenbuch and GISA.',
          line: 'Purpose of this website (Blattlinie): information about BizPartnerCheck and operation of the service.',
        },
      },
      liability: {
        title: 'Liability for content and links',
        text: {
          content:
            'We keep the content of this website up to date with care. Check results show what the official sources said at the time of the check; we cannot guarantee that the sources are complete or correct.',
          links:
            'Links lead to websites of other providers, such as the official sources. We are not responsible for their content.',
        },
      },
    },
  },
  privacy: {
    title: 'Privacy notice',
    intro:
      'This notice explains which personal data BizPartnerCheck processes, why, for how long, and which rights you have under the General Data Protection Regulation (GDPR). It is for the users of BizPartnerCheck and for the people whose names appear in the official registers we check.',
    sections: {
      controller: {
        title: 'Who is responsible',
        text: {
          controller:
            'Controller: {{operator}}, {{address}}. E-mail: {{email}}. For questions about your data, write to this address.',
          customers:
            'An organisation that checks its business partners with BizPartnerCheck decides which partners it checks. For the check results of an organisation, that organisation is responsible as well.',
        },
      },
      purposes: {
        title: 'Purposes',
        list: {
          accounts: 'Accounts and sign-in: creating your account, signing you in and giving you the rights of your role.',
          checks: 'Partner checks: asking the official sources about a business partner and showing the result.',
          proof:
            'Proof: keeping each check as a record that cannot be changed later, with who started it, the answers of the sources and the notes and decisions on it.',
          security: 'Security: recording sign-ins and important changes in a security log, to detect and investigate misuse.',
          requests: 'Answering your requests, for example to export or delete data.',
        },
      },
      legalBasis: {
        title: 'Legal basis',
        list: {
          contract: 'Accounts, checks and proof: performance of the contract with you or your organisation (Art. 6(1)(b) GDPR).',
          records:
            'Keeping checks for 7 years: the retention duty for business records (§ 132 BAO) of the organisation that ran the check (Art. 6(1)(c) GDPR).',
          registers:
            'Data about people in official registers: the legitimate interest of businesses in checking their partners, for example to avoid working with fake companies or being liable for social insurance contributions (Art. 6(1)(f) GDPR).',
          security: 'Security log: the legitimate interest in a secure service (Art. 6(1)(f) GDPR).',
        },
      },
      categories: {
        title: 'Which data',
        list: {
          users: 'Users: name, e-mail address, role and organisation.',
          activity:
            'Activity: who started a check, who wrote a note or a decision, who created or revoked an API token, with name and e-mail address.',
          securityLog: 'Security log: the e-mail address of the person who acted and of the person affected, and the IP address.',
          partners:
            'Business partners: company name, VAT number and company register number. For a sole trader, the company name is a person’s name.',
          sources:
            'Answers of the sources: the name and address registered for a VAT number (VIES) or on the HFU list; managing directors and owners with their roles and start dates (Firmenbuch); the person responsible for a trade licence (GISA).',
          bmf: 'BMF list of fake companies: names, addresses and, for individuals, dates of birth, as published by the Ministry of Finance.',
          notStored:
            'Not stored: birth dates, private addresses and citizenship from the Firmenbuch, payment data, and any tracking or analytics data. Passwords are only kept, encrypted, by the sign-in service.',
        },
      },
      sources: {
        title: 'Where the data comes from',
        text: {
          you: 'Account data and business partners come from you or your organisation.',
          registers:
            'Register data comes from public official sources: VIES (European Commission), the HFU list (Austrian social insurance), the list of fake companies (Austrian Ministry of Finance), the Firmenbuch (Austrian Ministry of Justice) and GISA (the Austrian trade licence register).',
        },
      },
      recipients: {
        title: 'Who receives data',
        text: {
          sources:
            'To check a partner, we send its VAT number, company register number or name to the source that is asked. For the HFU list, the VAT number of your organisation is sent as the requester, as the service requires.',
          noSale: 'We do not sell data and do not pass it on for advertising.',
          hosting:
            'The service, its database and its sign-in service run on our own server. E-mails such as the registration link or a password reset are sent through a mail provider.',
        },
      },
      retention: {
        title: 'How long data is kept',
        list: {
          checks:
            'Checks, with their records, source answers, notes and decisions: 7 years after the check (§ 132 BAO), then deleted automatically.',
          accounts: 'Accounts: until the user or the organisation is deleted.',
          organisation: 'Business partners, API tokens and the security log: until the organisation is deleted.',
          bmf: 'BMF list entries: as long as they are on the published list; removed entries are marked as removed.',
          export:
            'Administrators of an organisation can export all checks at any time and can delete the organisation with all its data.',
        },
      },
      storage: {
        title: 'Cookies and browser storage',
        text: {
          storage:
            'We use no tracking or advertising cookies. The sign-in service sets the cookies needed to keep you signed in. Your browser remembers your language and light or dark mode.',
        },
      },
      rights: {
        title: 'Your rights',
        list: {
          access: 'Access to your data (Art. 15 GDPR).',
          rectification: 'Correction of wrong data (Art. 16 GDPR).',
          erasure: 'Deletion (Art. 17 GDPR), unless we must keep the data, for example for the 7-year retention period.',
          restriction: 'Restriction of processing (Art. 18 GDPR).',
          portability: 'Receiving your data in a common format (Art. 20 GDPR).',
          objection:
            'Objection to processing based on a legitimate interest (Art. 21 GDPR). This applies in particular to people whose data comes from official registers.',
        },
        text: {
          contact: 'To use these rights, write to {{email}}.',
          complaint:
            'You can also complain to the Austrian Data Protection Authority (Datenschutzbehörde), Barichgasse 40–42, 1030 Vienna, dsb.gv.at.',
        },
      },
      security: {
        title: 'Security',
        text: {
          measures:
            'Connections are encrypted. Each organisation only sees its own data, and every user only gets the rights of their role. Each check record has a fingerprint, so any later change can be detected.',
        },
      },
    },
  },
  terms: {
    title: 'Terms of use',
    intro: 'These terms apply to the use of BizPartnerCheck, in the web app and through the API.',
    sections: {
      service: {
        title: 'The service',
        text: {
          service:
            'BizPartnerCheck checks business partners against official registers and lists and keeps each check as proof. It is a student project at {{institution}}; it may change and is not always available.',
        },
      },
      results: {
        title: 'Results are information only',
        text: {
          disclaimer: '{{disclaimer}}',
          sources:
            'The sources can be unavailable, out of date or wrong. A source that did not answer is shown as missing, never as fine.',
        },
      },
      accounts: {
        title: 'Accounts',
        list: {
          personal: 'Each account is personal. Keep your password and your API tokens secret.',
          admins: 'The administrators of an organisation decide who has access and with which role.',
          report: 'Tell us at once at {{email}} if you think someone else is using your account or a token.',
        },
      },
      use: {
        title: 'Permitted use',
        list: {
          purpose: 'Only check business partners for a legitimate business purpose.',
          people:
            'Do not use the service to collect information about private people, for example by searching names in the registers.',
          load: 'Do not send more requests than you need, and do not try to get around limits or security measures.',
        },
      },
      data: {
        title: 'Data',
        text: {
          privacy: 'How we handle personal data is explained in the privacy notice.',
          export: 'Your organisation can export its checks at any time.',
        },
      },
      liability: {
        title: 'Liability',
        text: {
          liability:
            'We are liable for damage caused intentionally or by gross negligence and, in any case, for personal injury. Otherwise our liability is excluded, as far as the law allows.',
        },
      },
      law: {
        title: 'Changes and applicable law',
        text: {
          changes: 'We may change these terms; the date at the top shows the version.',
          law: 'Austrian law applies, without its conflict-of-law rules.',
        },
      },
    },
  },
}
