/** Pieces shared by the request forms: layout, association picker, submit flow. */
import type { ReactNode } from 'react'
import { useQuery } from '@tanstack/react-query'
import Alert from '@mui/material/Alert'
import Autocomplete from '@mui/material/Autocomplete'
import Box from '@mui/material/Box'
import Button from '@mui/material/Button'
import CircularProgress from '@mui/material/CircularProgress'
import InputAdornment from '@mui/material/InputAdornment'
import MenuItem from '@mui/material/MenuItem'
import Paper from '@mui/material/Paper'
import TextField from '@mui/material/TextField'
import Typography from '@mui/material/Typography'
import ArrowBackIcon from '@mui/icons-material/ArrowBack'
import { Link } from 'react-router-dom'
import { REFERENCE_STALE_TIME, fetchAssociations, queryKeys } from '../../api/queries'
import { useAuth } from '../../context/AuthContext'
import type { Association } from '../../types'
import { isMoney } from './submit'
import type { RequestSubmit } from './submit'

interface ShellProps {
  title: string
  intro: string
  req: RequestSubmit
  onAnother: () => void
  canSubmit: boolean
  submitLabel: string
  onSubmit: () => void
  children: ReactNode
}

/** Page frame for a request form, with the sent confirmation in place of the form. */
export function RequestFormShell(props: ShellProps) {
  const { user } = useAuth()
  const { req } = props
  const p = {
    ...props,
    result: req.result,
    error: req.error,
    sending: req.sending,
  }
  return (
    <Box maxWidth={760}>
      <Button
        component={Link}
        to="/requests"
        startIcon={<ArrowBackIcon />}
        size="small"
        sx={{ mb: 1 }}
      >
        All requests
      </Button>
      <Typography variant="h5" fontWeight={700}>
        {p.title}
      </Typography>
      <Typography variant="body2" color="text.secondary" mb={3}>
        {p.intro}
      </Typography>

      {p.result ? (
        <Paper variant="outlined" sx={{ p: 3, borderRadius: 2 }}>
          <Alert severity="success" sx={{ mb: 2 }}>
            <strong>{p.result.subject}</strong> was sent to {p.result.sent_to.join(', ')}. A copy
            was emailed to you at {p.result.receipt_to}.
          </Alert>
          <Button variant="contained" onClick={p.onAnother}>
            Submit another
          </Button>
        </Paper>
      ) : (
        <Paper
          component="form"
          variant="outlined"
          sx={{ p: { xs: 2, md: 3 }, borderRadius: 2 }}
          onSubmit={(e) => {
            e.preventDefault()
            if (p.canSubmit && !p.sending) p.onSubmit()
          }}
        >
          <Box display="flex" flexDirection="column" gap={2.5}>
            {user && (
              <Box display="grid" gridTemplateColumns={{ xs: '1fr', sm: '1fr 1fr' }} gap={2}>
                <TextField
                  label="Submitted by"
                  value={`${user.fname} ${user.lname}`}
                  size="small"
                  InputProps={{ readOnly: true }}
                />
                <TextField
                  label="Your email"
                  value={user.email}
                  size="small"
                  InputProps={{ readOnly: true }}
                  helperText="Your receipt goes here"
                />
              </Box>
            )}
            {p.children}
            {p.error && <Alert severity="error">{p.error}</Alert>}
            <Box>
              <Button
                type="submit"
                variant="contained"
                disabled={!p.canSubmit || p.sending}
                startIcon={p.sending ? <CircularProgress size={14} color="inherit" /> : undefined}
              >
                {p.submitLabel}
              </Button>
            </Box>
          </Box>
        </Paper>
      )}
    </Box>
  )
}

/** Active associations the user can see (managers: their own), A to Z. */
export function AssociationField({
  value,
  onChange,
}: {
  value: string
  onChange: (id: string) => void
}) {
  const { data: associations = [], isLoading } = useQuery({
    queryKey: queryKeys.associations,
    queryFn: fetchAssociations,
    staleTime: REFERENCE_STALE_TIME,
    select: (data: Association[]) =>
      data.filter((a) => a.is_active).sort((a, b) => a.legal_name.localeCompare(b.legal_name)),
  })
  return (
    <Autocomplete
      options={associations}
      loading={isLoading}
      value={associations.find((a) => a.id === value) ?? null}
      onChange={(_, a) => onChange(a?.id ?? '')}
      getOptionLabel={(a) => `${a.legal_name} (${a.filter_name} · ${a.location_name})`}
      isOptionEqualToValue={(a, b) => a.id === b.id}
      renderInput={(params) => (
        <TextField {...params} label="Association name" size="small" required />
      )}
    />
  )
}

export function SelectField({
  label,
  value,
  options,
  onChange,
  required = true,
}: {
  label: string
  value: string
  options: string[]
  onChange: (v: string) => void
  required?: boolean
}) {
  return (
    <TextField
      select
      label={label}
      value={value}
      onChange={(e) => onChange(e.target.value)}
      size="small"
      required={required}
    >
      {options.map((o) => (
        <MenuItem key={o} value={o}>
          {o}
        </MenuItem>
      ))}
    </TextField>
  )
}

/** A dollar amount; keeps the raw text so typing "12." isn't fought. */
export function MoneyField({
  label,
  value,
  onChange,
  required = true,
}: {
  label: string
  value: string
  onChange: (v: string) => void
  required?: boolean
}) {
  const bad = value !== '' && !isMoney(value)
  return (
    <TextField
      label={label}
      value={value}
      onChange={(e) => onChange(e.target.value.replace(/[$,\s]/g, ''))}
      size="small"
      required={required}
      inputMode="decimal"
      error={bad}
      helperText={bad ? 'Enter an amount like 125.00' : undefined}
      InputProps={{ startAdornment: <InputAdornment position="start">$</InputAdornment> }}
    />
  )
}
