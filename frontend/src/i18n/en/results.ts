/** Words for check results (S4.x, S5.x). */
export const results = {
  notApplicable: 'Not applicable',
  error: 'Error',
  labels: {
    vies: { OK: 'Valid', FINDING: 'Invalid', REVIEW: 'Please review' },
    bmf: { OK: 'Not listed', FINDING: 'Listed', REVIEW: 'Possible match' },
    hfu: { OK: 'Listed', FINDING: 'Not listed', REVIEW: 'Please review' },
    firmenbuch: { OK: 'Registered', FINDING: 'Flagged', REVIEW: 'Please review' },
    gisa: { OK: 'Active licence', FINDING: 'No active licence', REVIEW: 'Please review' },
  },
  sources: { bmf: 'BMF list', hfu: 'HFU list' },
  notInRegister: 'Not in register',
  noLicenceFound: 'No licence found',
  function: 'Function',
  licenceSummary_one: '{{count}} licence, {{active}} active',
  licenceSummary_other: '{{count}} licences, {{active}} active',
  licenceState: {
    active: 'Active',
    suspended: 'Suspended (ruhend)',
    ended: 'Ended',
    unknown: 'Status unclear',
  },
}

/** The overall traffic light (S5.2). */
export const overall = {
  title: 'Overall result',
  badgeLabel: 'Overall result: {{level}}. Open the result.',
  announce: 'Overall result: {{level}}.',
  noExplanation: 'The source gave no explanation.',
  source: 'Source',
  retrieved: 'Retrieved',
  dataAge: 'Data age',
  listAsOf: 'list as of',
  noAnswer: 'This source gave no answer, so its result is missing.',
  notChecked: 'Not checked',
  notSetUp: '{{source}} is not set up on this server, so it was not part of this check.',
  sourceDescriptions: {
    VIES: 'EU VIES service (European Commission)',
    BMF: 'BMF list of fake companies (Austrian Ministry of Finance)',
    HFU: 'HFU list (ÖGK, Austrian health insurance fund)',
    FIRMENBUCH: 'Firmenbuch (Austrian company register, JustizOnline)',
    GISA: 'GISA (Austrian business licence register)',
  },
  levelTitle: {
    GREEN: 'Green: no problems found',
    YELLOW: 'Yellow: not confirmed',
    RED: 'Red: problem found',
  },
  levelShort: { GREEN: 'Green', YELLOW: 'Yellow', RED: 'Red' },
  minutes_one: '{{count}} minute',
  minutes_other: '{{count}} minutes',
  hours_one: '{{count}} hour',
  hours_other: '{{count}} hours',
  days_one: '{{count}} day',
  days_other: '{{count}} days',
  age: {
    notAsked: 'Not asked, the source does not apply',
    noData: 'No data received',
    live: 'Live answer from the source',
    listAge: 'List was {{duration}} old',
  },
  kind: {
    problem: 'Problem found',
    missing: 'Information missing',
    review: 'Please review',
    'not-applicable': 'Does not apply',
    fine: 'No problem',
  },
  disclaimer:
    'This result is information only. It shows what the official sources said at the time of the check. The decision whether to work with this partner stays with you.',
}

/** One check result (partner list and partner page). */
export const checkResult = {
  viesNoDetails: 'Name and address are not shared by this country.',
  consultationNumber: 'Consultation number',
  listAsOf: 'List as of',
  olderThan24h: '(older than 24 hours)',
  legalForm: 'Legal form',
  seat: 'Seat',
  registerNumber: 'Register no.',
  registerFlags: 'Register flags',
  ended: '(ended)',
  persons: 'Managing directors and owners',
  nameNotGiven: 'Name not given',
  since: 'since {{date}}',
  licences: 'Business licences',
  licence: 'Licence',
  responsiblePerson: 'Responsible person:',
  noManager: 'none registered (the owner is responsible)',
}
