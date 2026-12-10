# app/config/request_forms.py
"""Who receives each staff request form, and the fixed choices on them.

Every address on a form's list goes on the same email. Change the lists here;
the option lists are mirrored in frontend/src/pages/requests/options.ts.
"""

COUPON_ORDER_RECIPIENTS = [
    "tavery@cscmsi.com",
    "jfernandez@cscmsi.com",
    "jchristianson@cscmsi.com",
]

EMERGENCY_CHECK_RECIPIENTS = [
    "cscaccounting@cscmsi.com",
    "dmurphy@cscmsi.com",
    "amurphy@cscmsi.com",
    "bkollath@cscmsi.com",
    "mhernandez@cscmsi.com",
    "jchristianson@cscmsi.com",
]

BANK_UPDATE_RECIPIENTS = [
    "mking@cscmsi.com",
    "jchristianson@cscmsi.com",
]

# ─── Choices ─────────────────────────────────────────────────────────────────

COUPON_BANKS = ["Truist", "Centennial Bank", "Huntington Bank"]
ASSESSMENT_TYPES = ["Regular Assessment", "Special Assessment"]
COUPON_FREQUENCIES = [
    "One Time Only",
    "Monthly",
    "Every Other Month",
    "Quarterly",
    "Semi-Annual",
    "Annual",
]

AP_PROCESSORS = ["Desire' Murphy"]
BANK_ACCOUNT_TYPES = ["Operating", "Reserve", "Other - Use Comments Below"]
INVOICE_HANDLING = [
    "Invoice Has Already Been Submitted",
    "Invoice Is Attached",
    "There Will Be No Invoice",
    "Other - Explain Below In Comments",
]

BANK_UPDATE_TYPES = ["New Bank Account", "Signature Update"]
BANK_UPDATE_BANKS = ["Truist Bank", "Centennial Bank", "Huntington Bank", "Bank of Ozk"]
MAX_SIGNERS = 5

# Optional invoice on the emergency check request: one PDF, attached to the
# email that goes to accounting.
INVOICE_MAX_BYTES = 10 * 1024 * 1024
