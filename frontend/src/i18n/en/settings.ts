/** Settings (organisation, appearance, language) and data retention (S6.5). */
export const settings = {
  title: 'Settings',
  description: 'How the app looks for you, and the details of your organization.',
  loadFailed: 'Could Not Load the Settings',
  loading: 'Loading the settings…',
  organization: 'Organization',
  adminsOnly: 'Only organization admins can change these settings.',
  askAdmin: 'Only organization admins can change these settings. Ask an admin of your organization.',
  name: 'Name',
  ownVat: 'Own VAT Number',
  ownVatHint:
    'Sent to VIES with every VAT check, as the requester. VIES then returns a consultation number as proof of the check. Without it the HFU list cannot be asked, and checks of Austrian partners stay yellow.',
  licencePresets: 'Licence Presets',
  licencePresetsHint: 'Licences that are pre-selected when you start a new check (coming soon).',
  saved: 'Saved',
  saveChanges: 'Save Changes',
  vatSaved: 'Own VAT number {{vat}} saved.',
  vatRemoved: 'Own VAT number removed.',
  appearance: {
    title: 'Appearance',
    description: 'How BizPartnerCheck looks in this browser.',
    theme: 'Theme',
    light: { label: 'Light', hint: 'Default' },
    dark: { label: 'Dark', hint: 'Easier at night' },
    system: { label: 'System', hint: 'Like your device' },
  },
  language: {
    title: 'Language',
    description: 'The language of BizPartnerCheck in this browser. Without a choice, your browser’s language is used.',
  },
}

export const retention = {
  title: 'Data and retention',
  description_one:
    'Checks are kept for {{count}} year and then deleted automatically, together with their stored results and notes.',
  description_other:
    'Checks are kept for {{count}} years and then deleted automatically, together with their stored results and notes.',
  exportTitle: 'Export all checks',
  exportHint:
    'One ZIP file with every check as JSON and CSV, and the PDF report of each check. Each check keeps its hash, so it can still be verified later.',
  reportLanguage: 'Language of the reports',
  reportsEn: 'Reports in English',
  reportsDe: 'Reports in German',
  deleteTitle: 'Delete organization',
  cannotUndo: 'This cannot be undone',
  deleteWarning:
    'Deletes all partners, checks, stored results, notes, API tokens and the security log of {{name}}, and the accounts of all its users, including yours. Export the checks first if you need them.',
  confirmLabel: 'Type the organization name to confirm',
  exactly: 'Exactly: {{name}}',
  deleting: 'Deleting…',
  deleteButton: 'Delete organization and all data',
}
