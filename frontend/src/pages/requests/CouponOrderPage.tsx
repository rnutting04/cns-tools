import { useState } from 'react'
import Box from '@mui/material/Box'
import TextField from '@mui/material/TextField'
import { AssociationField, MoneyField, RequestFormShell, SelectField } from './shared'
import { isMoney, isWholeNumber, useRequestSubmit } from './submit'
import { ASSESSMENT_TYPES, COUPON_BANKS, COUPON_FREQUENCIES } from './options'

const blank = () => ({
  association_id: '',
  bank: COUPON_BANKS[0],
  assessment_type: ASSESSMENT_TYPES[0],
  amount_per_coupon: '',
  coupons_per_unit: '',
  first_coupon_date: '',
  frequency: COUPON_FREQUENCIES[0],
  grace_period_days: '',
  late_fee_amount: '',
  interest: '',
  comments: '',
})

export default function CouponOrderPage() {
  const [f, setF] = useState(blank)
  const set = (k: keyof ReturnType<typeof blank>) => (v: string) => setF((s) => ({ ...s, [k]: v }))
  const req = useRequestSubmit('/api/requests/coupon-order')

  const canSubmit = Boolean(
    f.association_id &&
    isMoney(f.amount_per_coupon) &&
    Number(f.amount_per_coupon) > 0 &&
    isWholeNumber(f.coupons_per_unit) &&
    Number(f.coupons_per_unit) >= 1 &&
    f.first_coupon_date &&
    isWholeNumber(f.grace_period_days) &&
    isMoney(f.late_fee_amount),
  )

  return (
    <RequestFormShell
      title="Coupon Ordering"
      intro="Order assessment coupons for an association. Accounting gets one email with everything below."
      req={req}
      onAnother={() => {
        setF(blank())
        req.reset()
      }}
      canSubmit={canSubmit}
      submitLabel="Submit coupon order"
      onSubmit={() =>
        void req.submit({
          ...f,
          coupons_per_unit: Number(f.coupons_per_unit),
          grace_period_days: Number(f.grace_period_days),
          test_recipients: req.testRecipients,
        })
      }
    >
      <SelectField
        label="Name of bank"
        value={f.bank}
        options={COUPON_BANKS}
        onChange={set('bank')}
      />
      <AssociationField value={f.association_id} onChange={set('association_id')} />
      <SelectField
        label="Type of assessment"
        value={f.assessment_type}
        options={ASSESSMENT_TYPES}
        onChange={set('assessment_type')}
      />
      <Box display="grid" gridTemplateColumns={{ xs: '1fr', sm: '1fr 1fr' }} gap={2}>
        <MoneyField
          label="New assessment amount per coupon"
          value={f.amount_per_coupon}
          onChange={set('amount_per_coupon')}
        />
        <TextField
          label="No. of coupons per unit or lot"
          value={f.coupons_per_unit}
          onChange={(e) => set('coupons_per_unit')(e.target.value.replace(/\D/g, ''))}
          size="small"
          inputMode="numeric"
          required
        />
        <TextField
          label="Date first coupon begins"
          type="date"
          value={f.first_coupon_date}
          onChange={(e) => set('first_coupon_date')(e.target.value)}
          size="small"
          InputLabelProps={{ shrink: true }}
          required
        />
        <SelectField
          label="Frequency"
          value={f.frequency}
          options={COUPON_FREQUENCIES}
          onChange={set('frequency')}
        />
        <TextField
          label="Grace period for late fee message (days)"
          value={f.grace_period_days}
          onChange={(e) => set('grace_period_days')(e.target.value.replace(/\D/g, ''))}
          size="small"
          inputMode="numeric"
          required
        />
        <MoneyField
          label="Late fee amount"
          value={f.late_fee_amount}
          onChange={set('late_fee_amount')}
        />
        <TextField
          label="Interest %"
          value={f.interest}
          onChange={(e) => set('interest')(e.target.value)}
          size="small"
          helperText='If applicable: a % or "None"'
          inputProps={{ maxLength: 50 }}
        />
      </Box>
      <TextField
        label="Comments"
        value={f.comments}
        onChange={(e) => set('comments')(e.target.value)}
        size="small"
        multiline
        minRows={3}
        helperText="If a special assessment, add the reason"
        inputProps={{ maxLength: 5000 }}
      />
    </RequestFormShell>
  )
}
