import { useState } from 'react'
import Box from '@mui/material/Box'
import Checkbox from '@mui/material/Checkbox'
import FormControl from '@mui/material/FormControl'
import FormControlLabel from '@mui/material/FormControlLabel'
import FormGroup from '@mui/material/FormGroup'
import FormLabel from '@mui/material/FormLabel'
import TextField from '@mui/material/TextField'
import Typography from '@mui/material/Typography'
import { AssociationField, RequestFormShell, SelectField } from './shared'
import { useRequestSubmit } from './submit'
import { BANK_UPDATE_BANKS, BANK_UPDATE_TYPES, MAX_SIGNERS } from './options'
import { isEmail } from '../../components/reminders/format'

type Signer = { name: string; title: string; email: string; phone: string }
const blankSigner = (): Signer => ({ name: '', title: '', email: '', phone: '' })

const blank = () => ({
  update_types: [] as string[],
  association_id: '',
  bank: '',
  new_account_details: '',
  signers: Array.from({ length: MAX_SIGNERS }, blankSigner),
  controlling_person: '',
})

export default function BankUpdatePage() {
  const [f, setF] = useState(blank)
  const req = useRequestSubmit('/api/requests/bank-update')

  const toggleType = (t: string, on: boolean) =>
    setF((s) => ({
      ...s,
      update_types: on ? [...s.update_types, t] : s.update_types.filter((x) => x !== t),
    }))
  const setSigner = (i: number, k: keyof Signer, v: string) =>
    setF((s) => ({
      ...s,
      signers: s.signers.map((sg, j) => (j === i ? { ...sg, [k]: v } : sg)),
    }))

  const badEmail = (sg: Signer) => sg.email.trim() !== '' && !isEmail(sg.email.trim())
  const canSubmit = Boolean(
    f.association_id && f.bank && f.controlling_person.trim() && !f.signers.some(badEmail),
  )

  return (
    <RequestFormShell
      title="Bank Account Update"
      intro="A new bank account or a change of signers. The bank team gets one email with everything below."
      req={req}
      onAnother={() => {
        setF(blank())
        req.reset()
      }}
      canSubmit={canSubmit}
      submitLabel="Send update request"
      onSubmit={() => void req.submit({ ...f, test_recipients: req.testRecipients })}
    >
      <FormControl>
        <FormLabel sx={{ typography: 'body2', fontWeight: 600 }}>Update is for</FormLabel>
        <FormGroup row>
          {BANK_UPDATE_TYPES.map((t) => (
            <FormControlLabel
              key={t}
              label={t}
              control={
                <Checkbox
                  checked={f.update_types.includes(t)}
                  onChange={(e) => toggleType(t, e.target.checked)}
                />
              }
            />
          ))}
        </FormGroup>
      </FormControl>
      <AssociationField
        value={f.association_id}
        onChange={(id) => setF((s) => ({ ...s, association_id: id }))}
      />
      <SelectField
        label="Bank name"
        value={f.bank}
        options={BANK_UPDATE_BANKS}
        onChange={(v) => setF((s) => ({ ...s, bank: v }))}
      />
      <TextField
        label="For new accounts: type of account needed, and for a CD the amount and term"
        value={f.new_account_details}
        onChange={(e) => setF((s) => ({ ...s, new_account_details: e.target.value }))}
        size="small"
        multiline
        minRows={3}
        inputProps={{ maxLength: 5000 }}
      />
      <TextField
        label="Name of controlling person"
        value={f.controlling_person}
        onChange={(e) => setF((s) => ({ ...s, controlling_person: e.target.value }))}
        size="small"
        required
        inputProps={{ maxLength: 200 }}
      />

      <Box>
        <Typography variant="subtitle1" fontWeight={700}>
          New signers on account
        </Typography>
        <Typography variant="body2" color="text.secondary" mb={1.5}>
          Fill in as many as you need; blank rows are left out.
        </Typography>
        <Box display="flex" flexDirection="column" gap={2}>
          {f.signers.map((sg, i) => (
            <Box key={i}>
              <Typography variant="body2" fontWeight={600} mb={1}>
                Signer #{i + 1}
              </Typography>
              <Box
                display="grid"
                gridTemplateColumns={{ xs: '1fr', sm: '1fr 1fr', md: 'repeat(4, minmax(0, 1fr))' }}
                gap={1.5}
              >
                <TextField
                  label="Name"
                  size="small"
                  value={sg.name}
                  onChange={(e) => setSigner(i, 'name', e.target.value)}
                />
                <TextField
                  label="Title"
                  size="small"
                  value={sg.title}
                  onChange={(e) => setSigner(i, 'title', e.target.value)}
                />
                <TextField
                  label="Email address"
                  size="small"
                  type="email"
                  value={sg.email}
                  error={badEmail(sg)}
                  helperText={badEmail(sg) ? 'Not an email address' : undefined}
                  onChange={(e) => setSigner(i, 'email', e.target.value)}
                />
                <TextField
                  label="Phone"
                  size="small"
                  type="tel"
                  value={sg.phone}
                  onChange={(e) => setSigner(i, 'phone', e.target.value)}
                />
              </Box>
            </Box>
          ))}
        </Box>
      </Box>
    </RequestFormShell>
  )
}
