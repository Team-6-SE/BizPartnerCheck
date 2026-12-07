/** The public landing page. */
export const landing = {
  pageTitle: 'BizPartnerCheck: check business partners in one click',
  heroHeading: 'BizPartnerCheck: check business partners against official registers',
  getStarted: 'Get Started',
  learnMore: 'Learn more about BizPartnerCheck',
  language: 'Language of this page',
  signInUnreachable: 'The sign-in service cannot be reached right now. Please try again in a moment.',
  sources: {
    vies: {
      name: 'VIES',
      owner: 'European Commission',
      question: 'Is the VAT number valid, and which name and address are registered for it?',
    },
    bmf: {
      name: 'BMF list of fake companies',
      owner: 'Austrian Ministry of Finance',
      question: 'Is the partner on the official list of shell companies (Scheinunternehmen)?',
    },
    hfu: {
      name: 'HFU list',
      owner: 'Austrian Health Insurance Fund (ÖGK)',
      question: 'Is the partner on the HFU list, so that you are not liable for its social insurance contributions?',
    },
    firmenbuch: {
      name: 'Firmenbuch',
      owner: 'Austrian Ministry of Justice',
      question: 'Does the company exist, is it still active, and who manages it?',
    },
    gisa: {
      name: 'GISA',
      owner: 'Austrian Ministry of Economy',
      question: 'Which trade licences does the partner hold, and are they active?',
    },
  },
  registers: { vies: 'VIES', bmf: 'BMF list', hfu: 'HFU list', firmenbuch: 'Firmenbuch', gisa: 'GISA' },
  preview: {
    label: 'Example result of a check',
    checking: 'Checking',
    foot: 'Checked today at 09:41. Example data.',
    results: { vies: 'Valid', bmf: 'Not listed', hfu: 'Listed', firmenbuch: 'Registered', gisa: 'Active licence' },
  },
  statement: 'Check everything in one click',
  statementLeadStart:
    'Before you sign a contract or order work, BizPartnerCheck asks the EU VAT database and the Austrian authorities about your partner. You get ',
  statementLeadStrong: 'one clear answer per register',
  statementLeadEnd: ', with the time of the check, and you can show it later.',
  check: 'Check',
  sourcesTitle: 'What we ask, and where',
  howTitle: 'From sign-up to a checked partner in minutes',
  steps: {
    register: {
      title: 'Register your company',
      text: 'Confirm your e-mail address, set a password and connect an authenticator app.',
    },
    add: {
      title: 'Add your partners',
      text: 'By VAT number, by company register number (FN) or both. The format is checked as you type.',
    },
    check: {
      title: 'Check with one click',
      text: 'All registers are asked at once. Each answer shows what it means and what to do next.',
    },
  },
  trustTitle: 'Made to hold up when someone asks',
  trust: {
    private: {
      title: 'Your partners stay yours',
      text: 'Every organization sees only its own partners and results. Others get no access, not even to the fact that a partner exists.',
    },
    mfa: {
      title: 'Two-step sign-in',
      text: 'Accounts are protected by a password and an authenticator app. Every sign-in is written to your security log.',
    },
    proof: {
      title: 'Results you can show later',
      text: 'Each result keeps the time of the check, the source and what the source answered, so you can prove the check happened.',
    },
    minimal: {
      title: 'Only what the check needs',
      text: 'For managing directors and owners we keep the name and the role. Birth dates and private addresses are not stored.',
    },
  },
  closingTitle: 'Start with your first partner',
  closingLead: 'Registration takes two minutes. You need your company name and an e-mail address.',
  register: 'Register your company',
  signIn: 'Sign in',
  footer: 'BizPartnerCheck is a student project of Team 6 at IMC Krems, 2026.',
}
