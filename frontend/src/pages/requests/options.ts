/** Fixed choices on the request forms. Mirrors backend/app/config/request_forms.py. */

export const COUPON_BANKS = ['Truist', 'Centennial Bank', 'Huntington Bank']
export const ASSESSMENT_TYPES = ['Regular Assessment', 'Special Assessment']
export const COUPON_FREQUENCIES = [
  'One Time Only',
  'Monthly',
  'Every Other Month',
  'Quarterly',
  'Semi-Annual',
  'Annual',
]

export const AP_PROCESSORS = ["Desire' Murphy"]
export const BANK_ACCOUNT_TYPES = ['Operating', 'Reserve', 'Other - Use Comments Below']
export const INVOICE_HANDLING = [
  'Invoice Has Already Been Submitted',
  'Invoice Is Attached',
  'There Will Be No Invoice',
  'Other - Explain Below In Comments',
]
export const INVOICE_ATTACHED = 'Invoice Is Attached'
export const INVOICE_ACCEPT = '.pdf,application/pdf'
export const INVOICE_MAX_BYTES = 10 * 1024 * 1024

export const BANK_UPDATE_TYPES = ['New Bank Account', 'Signature Update']
export const BANK_UPDATE_BANKS = [
  'Truist Bank',
  'Centennial Bank',
  'Huntington Bank',
  'Bank of Ozk',
]
export const MAX_SIGNERS = 5

// Mail-out request; mirrors backend/app/schemas/mail_out.py.
export const ENVELOPE_SIZES = ['Small', 'Medium', 'Large']
export const MAIL_OUT_MAX_ITEMS = 10

export const BILLING_WORKSHEET_VIDEO = 'https://www.loom.com/share/9177c0ad15394baabaeba09a3b0d9a28'
// "/copy" makes Google prompt for a personal copy, so nobody edits the master.
export const BILLING_WORKSHEET_COPY =
  'https://docs.google.com/spreadsheets/d/1iwH4yVT18gysEeEH3EddXBH0rWEO8y62BaIQLLprVF4/copy?usp=sharing'

export const isOther = (v: string) => v.startsWith('Other')
