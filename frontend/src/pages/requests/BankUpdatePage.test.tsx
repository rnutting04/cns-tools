import { describe, it, expect, vi, beforeEach, type Mock } from 'vitest'
import { render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { MemoryRouter } from 'react-router-dom'
import BankUpdatePage from './BankUpdatePage'

vi.mock('../../api/client', () => ({ default: { get: vi.fn(), post: vi.fn() } }))
vi.mock('sonner', () => ({ toast: { success: vi.fn() } }))
const auth = vi.hoisted(() => ({ role: 'super_admin' }))
vi.mock('../../context/AuthContext', () => ({
  useAuth: () => ({
    user: { role: auth.role, fname: 'Ryan', lname: 'N', email: 'ryan@example.com' },
  }),
}))

import apiClient from '../../api/client'
const api = apiClient as unknown as Record<'get' | 'post', Mock>

const assoc = {
  id: 'a1',
  legal_name: 'Cordova Villas Condominium Association, Inc.',
  filter_name: 'Cordova Villas',
  location_name: 'Bradenton',
  is_active: true,
}

beforeEach(() => {
  vi.clearAllMocks()
  window.scrollTo = vi.fn() as unknown as typeof window.scrollTo // jsdom lacks it
  auth.role = 'super_admin'
  api.get.mockResolvedValue({ data: [assoc] })
  api.post.mockResolvedValue({
    data: {
      subject: '[TEST] Bank Account Update for Cordova Villas',
      sent_to: ['ryan@example.com'],
      receipt_to: 'ryan@example.com',
      test: true,
    },
  })
})

function renderPage() {
  const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } })
  return render(
    <QueryClientProvider client={qc}>
      <MemoryRouter>
        <BankUpdatePage />
      </MemoryRouter>
    </QueryClientProvider>,
  )
}

async function fillRequired(user: ReturnType<typeof userEvent.setup>) {
  await user.click(screen.getByRole('combobox', { name: /association name/i }))
  await user.click(await screen.findByText(/Cordova Villas Condominium/))
  await user.click(screen.getByRole('combobox', { name: /bank name/i }))
  await user.click(await screen.findByRole('option', { name: 'Bank of Ozk' }))
  await user.type(screen.getByRole('textbox', { name: /controlling person/i }), 'Pat Lee')
}

describe('Request forms test mode', () => {
  it('super admins send to their own address by default', async () => {
    const user = userEvent.setup()
    renderPage()
    expect(screen.getByText(/Test mode: only the addresses below/)).toBeInTheDocument()
    expect(screen.getByRole('textbox', { name: /send test to/i })).toHaveValue('ryan@example.com')

    await fillRequired(user)
    await user.click(screen.getByRole('button', { name: /send update request/i }))

    expect(api.post).toHaveBeenCalledWith(
      '/api/requests/bank-update',
      expect.objectContaining({
        association_id: 'a1',
        bank: 'Bank of Ozk',
        controlling_person: 'Pat Lee',
        test_recipients: ['ryan@example.com'],
      }),
    )
    expect(await screen.findByText(/only \(test mode\)/)).toBeInTheDocument()
  })

  it('is hidden from everyone else, who always send for real', async () => {
    auth.role = 'manager'
    const user = userEvent.setup()
    renderPage()
    expect(screen.queryByText(/Test mode/)).not.toBeInTheDocument()

    await fillRequired(user)
    await user.click(screen.getByRole('button', { name: /send update request/i }))
    expect(api.post.mock.calls[0][1].test_recipients).toEqual([])
  })

  it('needs only the starred fields', async () => {
    const user = userEvent.setup()
    renderPage()
    const send = screen.getByRole('button', { name: /send update request/i })
    expect(send).toBeDisabled()
    await fillRequired(user)
    expect(send).toBeEnabled() // no update type, signers or account details given
  })
})
