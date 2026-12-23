/** Requests hub: staff forms that email the right team, plus how-to links. */
import type { ReactNode } from 'react'
import Box from '@mui/material/Box'
import Button from '@mui/material/Button'
import Card from '@mui/material/Card'
import CardActionArea from '@mui/material/CardActionArea'
import Typography from '@mui/material/Typography'
import ArrowForwardIcon from '@mui/icons-material/ArrowForward'
import ReceiptLongIcon from '@mui/icons-material/ReceiptLong'
import PaymentsIcon from '@mui/icons-material/Payments'
import AccountBalanceIcon from '@mui/icons-material/AccountBalance'
import TableChartIcon from '@mui/icons-material/TableChart'
import MarkunreadMailboxIcon from '@mui/icons-material/MarkunreadMailbox'
import OndemandVideoIcon from '@mui/icons-material/OndemandVideo'
import ContentCopyIcon from '@mui/icons-material/ContentCopy'
import { Link } from 'react-router-dom'
import { BILLING_WORKSHEET_COPY, BILLING_WORKSHEET_VIDEO } from './options'

interface ExternalLink {
  label: string
  href: string
  icon: ReactNode
}

interface Item {
  title: string
  description: string
  icon: ReactNode
  /** a form in the app; the whole card links to it */
  to?: string
  /** outside links, shown as buttons on the card */
  links?: ExternalLink[]
}

const ITEMS: Item[] = [
  {
    title: 'Coupon Ordering',
    description: 'Order assessment coupons for an association.',
    icon: <ReceiptLongIcon />,
    to: '/requests/coupon-order',
  },
  {
    title: 'Emergency Check Request',
    description: 'Request a check outside the normal run, with the invoice attached.',
    icon: <PaymentsIcon />,
    to: '/requests/emergency-check',
  },
  {
    title: 'Bank Account Update',
    description: 'Open a new bank account or change who can sign.',
    icon: <AccountBalanceIcon />,
    to: '/requests/bank-update',
  },
  {
    title: 'Mail-Out Request',
    description:
      'Fill out the Mail-Out Detail Sheet and Billing Worksheet together, then download both.',
    icon: <MarkunreadMailboxIcon />,
    to: '/requests/mail-out',
  },
  {
    title: 'Billing Worksheet',
    description: 'Make your own copy of the worksheet in Google Sheets, then follow the video.',
    icon: <TableChartIcon />,
    links: [
      { label: 'Make a copy', href: BILLING_WORKSHEET_COPY, icon: <ContentCopyIcon /> },
      { label: 'Watch directions', href: BILLING_WORKSHEET_VIDEO, icon: <OndemandVideoIcon /> },
    ],
  },
]

function CardBody({ t }: { t: Item }) {
  return (
    <Box width="100%">
      <Box display="flex" alignItems="center" gap={1.5} mb={1}>
        <Box
          sx={{
            width: 40,
            height: 40,
            borderRadius: 1.5,
            display: 'grid',
            placeItems: 'center',
            bgcolor: 'primary.main',
            color: 'primary.contrastText',
            flexShrink: 0,
          }}
        >
          {t.icon}
        </Box>
        <Typography variant="subtitle1" fontWeight={700} flex={1}>
          {t.title}
        </Typography>
        {t.to && <ArrowForwardIcon fontSize="small" sx={{ color: 'text.secondary' }} />}
      </Box>
      <Typography variant="body2" color="text.secondary">
        {t.description}
      </Typography>
      {t.links && (
        <Box display="flex" gap={1} flexWrap="wrap" mt={1.5}>
          {t.links.map((l, i) => (
            <Button
              key={l.href}
              href={l.href}
              target="_blank"
              rel="noopener noreferrer"
              size="small"
              variant={i === 0 ? 'contained' : 'outlined'}
              startIcon={l.icon}
            >
              {l.label}
            </Button>
          ))}
        </Box>
      )}
    </Box>
  )
}

export default function RequestsPage() {
  return (
    <Box>
      <Typography variant="h5" fontWeight={700} mb={1}>
        Requests
      </Typography>
      <Typography color="text.secondary" mb={3} maxWidth={720}>
        Send a request to the team that handles it. Each one goes out as a single email, and you get
        a copy as your receipt.
      </Typography>
      <Box
        display="grid"
        gridTemplateColumns={{
          xs: '1fr',
          sm: 'repeat(2, minmax(0, 1fr))',
          lg: 'repeat(4, minmax(0, 1fr))',
        }}
        gap={2}
      >
        {ITEMS.map((t) => (
          <Card key={t.title} variant="outlined" sx={{ borderRadius: 2 }}>
            {t.to ? (
              <CardActionArea
                component={Link}
                to={t.to}
                sx={{ p: 2.5, height: '100%', display: 'flex', alignItems: 'flex-start' }}
              >
                <CardBody t={t} />
              </CardActionArea>
            ) : (
              <Box p={2.5}>
                <CardBody t={t} />
              </Box>
            )}
          </Card>
        ))}
      </Box>
    </Box>
  )
}
