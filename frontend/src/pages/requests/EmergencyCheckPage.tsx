import { useRef, useState } from 'react'
import Box from '@mui/material/Box'
import Button from '@mui/material/Button'
import IconButton from '@mui/material/IconButton'
import TextField from '@mui/material/TextField'
import Typography from '@mui/material/Typography'
import AttachFileIcon from '@mui/icons-material/AttachFile'
import CloseIcon from '@mui/icons-material/Close'
import { AssociationField, MoneyField, RequestFormShell, SelectField } from './shared'
import { isMoney, useRequestSubmit } from './submit'
import {
  AP_PROCESSORS,
  BANK_ACCOUNT_TYPES,
  INVOICE_ACCEPT,
  INVOICE_ATTACHED,
  INVOICE_HANDLING,
  INVOICE_MAX_BYTES,
  isOther,
} from './options'

const blank = () => ({
  association_id: '',
  ap_processor: AP_PROCESSORS[0],
  bank_account_type: BANK_ACCOUNT_TYPES[0],
  amount: '',
  expense_accounts: '',
  payable_to: '',
  mailing_address: '',
  needed_by: '',
  invoice_handling: INVOICE_HANDLING[0],
  comments: '',
})

export default function EmergencyCheckPage() {
  const [f, setF] = useState(blank)
  const [invoice, setInvoice] = useState<File | null>(null)
  const [fileError, setFileError] = useState<string | null>(null)
  const fileInput = useRef<HTMLInputElement>(null)
  const set = (k: keyof ReturnType<typeof blank>) => (v: string) => setF((s) => ({ ...s, [k]: v }))
  const req = useRequestSubmit('/api/requests/emergency-check')

  const pickedOther = isOther(f.bank_account_type) || isOther(f.invoice_handling)
  const saysAttached = f.invoice_handling === INVOICE_ATTACHED
  const canSubmit = Boolean(
    f.association_id &&
    isMoney(f.amount) &&
    Number(f.amount) > 0 &&
    f.expense_accounts.trim() &&
    f.payable_to.trim() &&
    f.mailing_address.trim() &&
    f.needed_by,
  )

  const pickFile = (file: File | undefined) => {
    if (fileInput.current) fileInput.current.value = ''
    if (!file) return
    if (!/\.pdf$/i.test(file.name)) return setFileError('The invoice must be a PDF.')
    if (file.size > INVOICE_MAX_BYTES) return setFileError('The invoice must be 10 MB or smaller.')
    setFileError(null)
    setInvoice(file)
  }

  const send = () => {
    const form = new FormData()
    form.append('data', JSON.stringify({ ...f, test_recipients: req.testRecipients }))
    if (invoice) form.append('invoice', invoice)
    void req.submit(form)
  }

  return (
    <RequestFormShell
      title="Emergency Check Request"
      intro="Request a check outside the normal run. Accounting gets one email with everything below, and the invoice PDF attached if you add one."
      req={req}
      onAnother={() => {
        setF(blank())
        setInvoice(null)
        req.reset()
      }}
      canSubmit={canSubmit}
      submitLabel="Submit check request"
      onSubmit={send}
    >
      <AssociationField value={f.association_id} onChange={set('association_id')} />
      <Box display="grid" gridTemplateColumns={{ xs: '1fr', sm: '1fr 1fr' }} gap={2}>
        <SelectField
          label="Name of A/P processor"
          value={f.ap_processor}
          options={AP_PROCESSORS}
          onChange={set('ap_processor')}
        />
        <SelectField
          label="Bank account type"
          value={f.bank_account_type}
          options={BANK_ACCOUNT_TYPES}
          onChange={set('bank_account_type')}
        />
        <MoneyField label="Amount of check" value={f.amount} onChange={set('amount')} />
        <TextField
          label="Date & time needed (Eastern)"
          type="datetime-local"
          value={f.needed_by}
          onChange={(e) => set('needed_by')(e.target.value)}
          size="small"
          InputLabelProps={{ shrink: true }}
          required
        />
      </Box>
      <TextField
        label="Expense account(s) to post to"
        value={f.expense_accounts}
        onChange={(e) => set('expense_accounts')(e.target.value)}
        size="small"
        multiline
        minRows={2}
        required
        inputProps={{ maxLength: 2000 }}
      />
      <TextField
        label="Payable to"
        value={f.payable_to}
        onChange={(e) => set('payable_to')(e.target.value)}
        size="small"
        required
        inputProps={{ maxLength: 200 }}
      />
      <TextField
        label="Mailing address for check"
        value={f.mailing_address}
        onChange={(e) => set('mailing_address')(e.target.value)}
        size="small"
        multiline
        minRows={2}
        required
        inputProps={{ maxLength: 1000 }}
      />
      <SelectField
        label="Invoice handling"
        value={f.invoice_handling}
        options={INVOICE_HANDLING}
        onChange={set('invoice_handling')}
      />
      <Box>
        <Typography variant="body2" fontWeight={600} mb={0.5}>
          Upload invoice (PDF)
        </Typography>
        <input
          ref={fileInput}
          type="file"
          accept={INVOICE_ACCEPT}
          hidden
          onChange={(e) => pickFile(e.target.files?.[0])}
        />
        {invoice ? (
          <Box display="flex" alignItems="center" gap={1}>
            <AttachFileIcon fontSize="small" color="action" />
            <Typography variant="body2">{invoice.name}</Typography>
            <IconButton size="small" aria-label="Remove invoice" onClick={() => setInvoice(null)}>
              <CloseIcon fontSize="small" />
            </IconButton>
          </Box>
        ) : (
          <Button
            variant="outlined"
            size="small"
            startIcon={<AttachFileIcon />}
            onClick={() => fileInput.current?.click()}
          >
            Choose PDF
          </Button>
        )}
        <Typography
          variant="caption"
          color={fileError ? 'error' : 'text.secondary'}
          display="block"
          mt={0.5}
        >
          {fileError ??
            (saysAttached && !invoice
              ? 'You chose “Invoice Is Attached”, so add the PDF here. It goes on the email to accounting.'
              : 'Optional. Attached to the email that goes to accounting. Up to 10 MB.')}
        </Typography>
      </Box>
      <TextField
        label="Comments"
        value={f.comments}
        onChange={(e) => set('comments')(e.target.value)}
        size="small"
        multiline
        minRows={3}
        helperText={pickedOther ? 'You chose “Other”, so explain here' : undefined}
        inputProps={{ maxLength: 5000 }}
      />
    </RequestFormShell>
  )
}
