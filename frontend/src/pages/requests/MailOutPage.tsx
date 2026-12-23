/**
 * Mail-out request: answer the questions the Mail-Out Detail Sheet and the
 * Billing Worksheet share once, then download each with those fields filled.
 */
import { useState } from 'react'
import Alert from '@mui/material/Alert'
import Box from '@mui/material/Box'
import Button from '@mui/material/Button'
import Checkbox from '@mui/material/Checkbox'
import CircularProgress from '@mui/material/CircularProgress'
import Divider from '@mui/material/Divider'
import FormControlLabel from '@mui/material/FormControlLabel'
import IconButton from '@mui/material/IconButton'
import Paper from '@mui/material/Paper'
import TextField from '@mui/material/TextField'
import Tooltip from '@mui/material/Tooltip'
import Typography from '@mui/material/Typography'
import AddIcon from '@mui/icons-material/Add'
import ArrowBackIcon from '@mui/icons-material/ArrowBack'
import DeleteOutlineIcon from '@mui/icons-material/DeleteOutline'
import PictureAsPdfIcon from '@mui/icons-material/PictureAsPdf'
import TableChartIcon from '@mui/icons-material/TableChart'
import { Link } from 'react-router-dom'
import apiClient from '../../api/client'
import { useAuth } from '../../context/AuthContext'
import { AssociationField, SelectField } from './shared'
import { errorText, isWholeNumber } from './submit'
import { ENVELOPE_SIZES, MAIL_OUT_MAX_ITEMS } from './options'

type Doc = 'detail-sheet' | 'billing-worksheet'

interface Item {
  name: string
  pages: string
  color: boolean
  staple: boolean
}

const NO_ENVELOPE = 'None'
const blankItem = (): Item => ({ name: '', pages: '', color: false, staple: false })

function filenameFrom(disposition: string | undefined, fallback: string): string {
  const m = disposition?.match(/filename="([^"]+)"/)
  return m ? m[1] : fallback
}

/** With responseType 'blob' an error body arrives as a Blob; read it as JSON. */
async function blobError(err: unknown): Promise<string> {
  const data = (err as { response?: { data?: unknown } }).response?.data
  if (data instanceof Blob) {
    try {
      const text = await new Promise<string>((resolve, reject) => {
        const reader = new FileReader()
        reader.onload = () => resolve(String(reader.result))
        reader.onerror = () => reject(reader.error)
        reader.readAsText(data)
      })
      return errorText({ response: { data: JSON.parse(text) } })
    } catch {
      /* not JSON */
    }
  }
  return 'Could not make the document. Please try again.'
}

function Section({ title, hint }: { title: string; hint?: string }) {
  return (
    <Box>
      <Typography variant="subtitle1" fontWeight={700}>
        {title}
      </Typography>
      {hint && (
        <Typography variant="body2" color="text.secondary">
          {hint}
        </Typography>
      )}
    </Box>
  )
}

export default function MailOutPage() {
  const { user } = useAuth()
  const [f, setF] = useState(() => ({
    association_id: '',
    manager: user ? `${user.fname} ${user.lname}`.trim() : '',
    mail_by: '',
    mailing_affidavit: false,
    sets: '',
    envelope: 'Small',
    return_envelope: false,
    return_postage: false,
    election_packages: false,
    special_instructions: '',
    paper_only: false,
    proofread: false,
  }))
  const [items, setItems] = useState<Item[]>([blankItem()])
  const [busy, setBusy] = useState<Doc | null>(null)
  const [error, setError] = useState<string | null>(null)

  const set =
    <K extends keyof typeof f>(k: K) =>
    (v: (typeof f)[K]) =>
      setF((s) => ({ ...s, [k]: v }))
  const setItem = <K extends keyof Item>(i: number, k: K, v: Item[K]) =>
    setItems((rows) => rows.map((r, j) => (j === i ? { ...r, [k]: v } : r)))

  const filled = items.filter((it) => it.name.trim() || it.pages)
  const itemsOk =
    filled.length > 0 &&
    filled.every((it) => it.name.trim() && isWholeNumber(it.pages) && Number(it.pages) >= 1)
  const totalPages = filled.reduce((n, it) => n + (Number(it.pages) || 0), 0)
  const canDownload = Boolean(
    f.association_id &&
    f.manager.trim() &&
    f.mail_by &&
    itemsOk &&
    (f.sets === '' || Number(f.sets) >= 1),
  )

  const download = async (doc: Doc) => {
    setBusy(doc)
    setError(null)
    try {
      const body = {
        ...f,
        sets: f.sets ? Number(f.sets) : null,
        envelope: f.envelope === NO_ENVELOPE ? null : f.envelope,
        items: filled.map((it) => ({ ...it, pages: Number(it.pages) })),
      }
      const res = await apiClient.post<Blob>(`/api/requests/mail-out/${doc}`, body, {
        responseType: 'blob',
      })
      const fallback =
        doc === 'detail-sheet' ? 'Mail-Out Detail Sheet.pdf' : 'Billing Worksheet.xlsx'
      const url = URL.createObjectURL(res.data)
      const a = document.createElement('a')
      a.href = url
      a.download = filenameFrom(
        res.headers?.['content-disposition'] as string | undefined,
        fallback,
      )
      a.click()
      URL.revokeObjectURL(url)
    } catch (err) {
      setError(await blobError(err))
    } finally {
      setBusy(null)
    }
  }

  return (
    <Box maxWidth={820}>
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
        Mail-Out Request
      </Typography>
      <Typography variant="body2" color="text.secondary" mb={3}>
        Answer once and download the Mail-Out Detail Sheet and the Billing Worksheet with everything
        they share already filled in. The mail room finishes the rest (job #, copy-by date, labels
        printed by, who completed the mailing).
      </Typography>

      <Paper variant="outlined" sx={{ p: { xs: 2, md: 3 }, borderRadius: 2 }}>
        <Box display="flex" flexDirection="column" gap={2.5}>
          <Section title="Mailing" />
          <AssociationField value={f.association_id} onChange={set('association_id')} />
          <Box display="grid" gridTemplateColumns={{ xs: '1fr', sm: '1fr 1fr 1fr' }} gap={2}>
            <TextField
              label="Manager"
              value={f.manager}
              onChange={(e) => set('manager')(e.target.value)}
              size="small"
              required
              inputProps={{ maxLength: 100 }}
            />
            <TextField
              label="Mail by date"
              type="date"
              value={f.mail_by}
              onChange={(e) => set('mail_by')(e.target.value)}
              size="small"
              InputLabelProps={{ shrink: true }}
              required
            />
            <TextField
              label="Number of sets"
              value={f.sets}
              onChange={(e) => set('sets')(e.target.value.replace(/\D/g, ''))}
              size="small"
              inputMode="numeric"
              helperText="If known; fills labels and envelopes on the bill"
            />
          </Box>
          <FormControlLabel
            label="Mailing affidavit needed ($15 postal affidavit fee)"
            control={
              <Checkbox
                checked={f.mailing_affidavit}
                onChange={(e) => set('mailing_affidavit')(e.target.checked)}
              />
            }
          />

          <Divider />
          <Section
            title="List of items"
            hint="Each item separately, with how many pages it is. Up to 10."
          />
          <Box display="flex" flexDirection="column" gap={1}>
            {items.map((it, i) => (
              <Box
                key={i}
                display="grid"
                gridTemplateColumns={{ xs: '1fr 90px', sm: '1fr 90px auto auto 40px' }}
                gap={1}
                alignItems="center"
              >
                <TextField
                  label={`Item ${i + 1}`}
                  value={it.name}
                  onChange={(e) => setItem(i, 'name', e.target.value)}
                  size="small"
                  inputProps={{ maxLength: 80 }}
                />
                <TextField
                  label="# Pages"
                  value={it.pages}
                  onChange={(e) => setItem(i, 'pages', e.target.value.replace(/\D/g, ''))}
                  size="small"
                  inputMode="numeric"
                  error={Boolean(it.name.trim()) && !it.pages}
                />
                <FormControlLabel
                  label="Color"
                  control={
                    <Checkbox
                      checked={it.color}
                      onChange={(e) => setItem(i, 'color', e.target.checked)}
                    />
                  }
                />
                <FormControlLabel
                  label="Staple"
                  control={
                    <Checkbox
                      checked={it.staple}
                      onChange={(e) => setItem(i, 'staple', e.target.checked)}
                    />
                  }
                />
                <Tooltip title="Remove item">
                  <span>
                    <IconButton
                      aria-label={`Remove item ${i + 1}`}
                      disabled={items.length === 1}
                      onClick={() => setItems((rows) => rows.filter((_, j) => j !== i))}
                    >
                      <DeleteOutlineIcon fontSize="small" />
                    </IconButton>
                  </span>
                </Tooltip>
              </Box>
            ))}
          </Box>
          <Box display="flex" alignItems="center" justifyContent="space-between">
            <Button
              startIcon={<AddIcon />}
              size="small"
              disabled={items.length >= MAIL_OUT_MAX_ITEMS}
              onClick={() => setItems((rows) => [...rows, blankItem()])}
            >
              Add item
            </Button>
            <Typography variant="body2" color="text.secondary">
              Total pages: <strong>{totalPages}</strong>
            </Typography>
          </Box>

          <Divider />
          <Section title="Envelopes" />
          <Box display="grid" gridTemplateColumns={{ xs: '1fr', sm: '1fr 2fr' }} gap={2}>
            <SelectField
              label="Envelope size"
              value={f.envelope}
              options={[...ENVELOPE_SIZES, NO_ENVELOPE]}
              onChange={set('envelope')}
            />
            <Box display="flex" flexWrap="wrap" columnGap={2}>
              <FormControlLabel
                label="Return envelope"
                control={
                  <Checkbox
                    checked={f.return_envelope}
                    onChange={(e) => set('return_envelope')(e.target.checked)}
                  />
                }
              />
              <FormControlLabel
                label="Return envelope has postage"
                disabled={!f.return_envelope}
                control={
                  <Checkbox
                    checked={f.return_envelope && f.return_postage}
                    onChange={(e) => set('return_postage')(e.target.checked)}
                  />
                }
              />
              <FormControlLabel
                label="Election packages"
                control={
                  <Checkbox
                    checked={f.election_packages}
                    onChange={(e) => set('election_packages')(e.target.checked)}
                  />
                }
              />
            </Box>
          </Box>

          <Divider />
          <Section title="Instructions" />
          <TextField
            label="Specific instructions for mailing"
            value={f.special_instructions}
            onChange={(e) => set('special_instructions')(e.target.value)}
            size="small"
            multiline
            minRows={3}
            helperText='Leave blank for "No special instructions". Up to 6 lines on the sheet.'
            inputProps={{ maxLength: 1000 }}
          />
          <Box display="flex" flexDirection="column">
            <FormControlLabel
              label="Mail only to owners who have NOT signed up for electronic receipt"
              control={
                <Checkbox
                  checked={f.paper_only}
                  onChange={(e) => set('paper_only')(e.target.checked)}
                />
              }
            />
            <FormControlLabel
              label="Proofreading done (C&S name, association name, dates, times)"
              control={
                <Checkbox
                  checked={f.proofread}
                  onChange={(e) => set('proofread')(e.target.checked)}
                />
              }
            />
          </Box>

          {error && <Alert severity="error">{error}</Alert>}
          <Box display="flex" gap={1.5} flexWrap="wrap">
            {(
              [
                ['detail-sheet', 'Download Mail-Out Detail Sheet', <PictureAsPdfIcon key="i" />],
                ['billing-worksheet', 'Download Billing Worksheet', <TableChartIcon key="i" />],
              ] as const
            ).map(([doc, label, icon]) => (
              <Button
                key={doc}
                variant="contained"
                disabled={!canDownload || busy !== null}
                startIcon={busy === doc ? <CircularProgress size={14} color="inherit" /> : icon}
                onClick={() => void download(doc)}
              >
                {label}
              </Button>
            ))}
          </Box>
        </Box>
      </Paper>
    </Box>
  )
}
