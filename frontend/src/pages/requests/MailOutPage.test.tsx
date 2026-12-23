import { describe, it, expect, vi, beforeEach, type Mock } from 'vitest'
import { render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { MemoryRouter } from 'react-router-dom'
import MailOutPage from './MailOutPage'

vi.mock('../../api/client', () => ({ default: { get: vi.fn(), post: vi.fn() } }))
vi.mock('../../context/AuthContext', () => ({
  useAuth: () => ({
    user: { role: 'manager', fname: 'Dana', lname: 'Smith', email: 'dana@example.com' },
  }),
}))

import apiClient from '../../api/client'
const api = apiClient as unknown as Record<'get' | 'post', Mock>

const assoc = {
  id: 'a1',
  legal_name: 'Orange Village Condo Assn, Inc.',
  filter_name: 'Orange Village',
  location_name: 'Bradenton',
  is_active: true,
}

beforeEach(() => {
  vi.clearAllMocks()
  api.get.mockResolvedValue({ data: [assoc] })
  api.post.mockResolvedValue({
    data: new Blob(['x']),
    headers: { 'content-disposition': 'attachment; filename="Mail-Out Detail Sheet - OVC.pdf"' },
  })
  URL.createObjectURL = vi.fn(() => 'blob:x')
  URL.revokeObjectURL = vi.fn()
})

function renderPage() {
  const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } })
  return render(
    <QueryClientProvider client={qc}>
      <MemoryRouter>
        <MailOutPage />
      </MemoryRouter>
    </QueryClientProvider>,
  )
}

async function fillRequired(user: ReturnType<typeof userEvent.setup>) {
  await user.click(screen.getByRole('combobox', { name: /association name/i }))
  await user.click(await screen.findByText(/Orange Village Condo/))
  const mailBy = screen.getByLabelText(/mail by date/i)
  await user.type(mailBy, '2026-12-28')
  await user.type(screen.getByRole('textbox', { name: /^item 1$/i }), 'Agenda')
  await user.type(screen.getByRole('textbox', { name: /# pages/i }), '2')
}

describe('Mail-out request', () => {
  it('prefills the manager and waits for the required answers', async () => {
    const user = userEvent.setup()
    renderPage()
    expect(screen.getByRole('textbox', { name: /manager/i })).toHaveValue('Dana Smith')
    const pdf = screen.getByRole('button', { name: /download mail-out detail sheet/i })
    const xlsx = screen.getByRole('button', { name: /download billing worksheet/i })
    expect(pdf).toBeDisabled()
    expect(xlsx).toBeDisabled()
    await fillRequired(user)
    expect(pdf).toBeEnabled()
    expect(xlsx).toBeEnabled()
  })

  it('posts the shared answers for each document', async () => {
    const user = userEvent.setup()
    renderPage()
    await fillRequired(user)
    await user.type(screen.getByRole('textbox', { name: /number of sets/i }), '54')
    await user.click(screen.getByRole('button', { name: /add item/i }))
    expect(screen.getByText('2', { selector: 'strong' })).toBeInTheDocument() // blank row ignored

    await user.click(screen.getByRole('button', { name: /download billing worksheet/i }))
    expect(api.post).toHaveBeenCalledWith(
      '/api/requests/mail-out/billing-worksheet',
      expect.objectContaining({
        association_id: 'a1',
        manager: 'Dana Smith',
        mail_by: '2026-12-28',
        sets: 54,
        envelope: 'Small',
        items: [{ name: 'Agenda', pages: 2, color: false, staple: false }],
      }),
      { responseType: 'blob' },
    )

    await user.click(screen.getByRole('button', { name: /download mail-out detail sheet/i }))
    expect(api.post).toHaveBeenLastCalledWith(
      '/api/requests/mail-out/detail-sheet',
      expect.anything(),
      { responseType: 'blob' },
    )
  })

  it('shows the server error from a blob response', async () => {
    const user = userEvent.setup()
    api.post.mockRejectedValueOnce({
      response: {
        data: new Blob([JSON.stringify({ detail: "You aren't assigned to this association" })]),
      },
    })
    renderPage()
    await fillRequired(user)
    await user.click(screen.getByRole('button', { name: /download mail-out detail sheet/i }))
    expect(await screen.findByText(/aren't assigned to this association/)).toBeInTheDocument()
  })
})
