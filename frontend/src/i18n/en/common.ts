/** Texts used on many screens. */
export const common = {
  appName: 'BizPartnerCheck',
  comingSoon: 'Coming Soon',
  tryAgain: 'Try Again',
  loading: 'Loading',
  cancel: 'Cancel',
  save: 'Save',
  saving: 'Saving…',
  delete: 'Delete',
  close: 'Close',
  back: 'Back',
  yes: 'Yes',
  no: 'No',
  notProvided: 'Not provided',
  somethingWrong: 'Something went wrong. Please try again.',
  notAvailable: 'Not available',
  language: 'Language',
  languages: { en: 'English', de: 'Deutsch' },
  more: 'More',
  breadcrumb: 'Breadcrumb',
  toggleSidebar: 'Toggle Sidebar',
  sidebar: 'Sidebar',
  sidebarHint: 'Displays the mobile sidebar.',
}

export const notFound = {
  title: 'Page Not Found',
  description: 'This page does not exist or was moved.',
  emptyTitle: 'Nothing Here',
  emptyDescription: 'Check the address or use the menu.',
  goToDashboard: 'Go to Dashboard',
}

export const signIn = {
  signedInTitle: 'You Are Signed In',
  goToApp: 'Go to the App',
  idle: 'You were signed out after {{minutes}} minutes without activity.',
  signedOut: 'You are signed out.',
  intro: 'Sign in with the e-mail address and password of your BizPartnerCheck account.',
  title: 'Sign In to BizPartnerCheck',
  signIn: 'Sign In',
  unreachable: 'The sign-in service cannot be reached right now. Please try again in a moment.',
  newHere: 'New to BizPartnerCheck?',
  register: 'Register your company',
  notAvailableTitle: 'Sign-In Not Available',
  signingInTitle: 'Signing In',
  signingIn: 'Taking you to the sign-in page…',
  checking: 'Checking your sign-in…',
  problemTitle: 'Sign-In Problem',
  problem:
    'The sign-in could not be completed: it was interrupted (for example by the back button) or the sign-in service is not reachable.',
}

export const changes = {
  changedSinceLast: 'Changed since the last check: {{change}}',
  none: 'No changes since the previous check.',
  title: 'Changed since the previous check',
}

export const report = {
  failed: 'The report could not be downloaded. Please try again.',
  language: 'Report language',
  preparing: 'Preparing…',
  download: 'Download PDF',
}

export const registration = {
  title: 'Create Your Account',
  description: 'Register your company and start checking business partners.',
  company: 'Company name',
  admin: 'Administrator name',
  email: 'Email address',
  vat: 'VAT number (optional)',
  submit: 'Create Account',
  submitting: 'Creating account…',
  haveAccount: 'Already have an account?',
  signIn: 'Sign in',
  signInUnreachable: 'The sign-in service cannot be reached right now. Please try again in a moment.',
  successTitle: 'Check Your E-Mail',
  successHint: 'Open the link in the e-mail to confirm your address and set your password. Then you can sign in.',
  duplicateVat: 'An organisation with this VAT number is already registered.',
  required: 'This field is required.',
  invalidEmail: 'Please enter a valid email address.',
  language: 'Language',
  unavailable: 'The registration service is not connected yet.',
  success: 'Registration received! Please check your email for the verification link.',
  duplicateEmail: 'This email address is already registered.',
  registrationError: 'Registration failed. Please try again.',
}

/** Errors of the API client (api/client.ts). */
export const apiErrors = {
  unreachable: 'The server is not reachable. Is the backend running?',
  sessionEnded: 'Your session has ended. Please sign in again.',
  noOrganization: 'Your account is not assigned to an organization. Please contact your administrator.',
  signInNotAccepted: 'The server does not accept your sign-in right now. Please try again in a moment.',
  timeout: 'The server took too long to answer. Please try again.',
  failed: 'The request failed ({{status}}). Please try again.',
}
