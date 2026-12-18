import { describe, it, expect, vi, beforeEach, type Mock } from 'vitest'
import { render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { MemoryRouter } from 'react-router-dom'
import BankUpdatePage from './BankUpdatePage'

vi.mock('../../api/client', () => ({ default: { get: vi.fn(), post: vi.fn() } }))
vi.mock('sonner', () => ({ toast: { success: vi.fn() } }))
vi.mock('../../context/AuthContext', () => ({
  useAuth: () => ({
    user: { role: 'super_admin', fname: 'Ryan', lname: 'N', email: 'ryan@example.com' },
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
  api.get.mockResolvedValue({ data: [assoc] })
  api.post.mockResolvedValue({
    data: {
      subject: 'Bank Account Update for Cordova Villas',
      sent_to: ['accounting@example.com'],
      receipt_to: 'ryan@example.com',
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

describe('Bank update request', () => {
  it('sends the form and confirms who received it', async () => {
    const user = userEvent.setup()
    renderPage()
    expect(screen.queryByText(/test mode/i)).not.toBeInTheDocument()

    await fillRequired(user)
    await user.click(screen.getByRole('button', { name: /send update request/i }))

    expect(api.post).toHaveBeenCalledWith(
      '/api/requests/bank-update',
      expect.objectContaining({
        association_id: 'a1',
        bank: 'Bank of Ozk',
        controlling_person: 'Pat Lee',
      }),
    )
    expect(await screen.findByText(/was sent to accounting@example.com/)).toBeInTheDocument()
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
