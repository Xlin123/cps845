import { fireEvent, render, screen, waitFor } from '@testing-library/react'
import { afterEach, describe, expect, it, vi } from 'vitest'
import App from '../src/App'

function mockFetchSequence(responses: Array<{ status: number; body: unknown }>) {
  let call = 0
  const fetchMock = vi.fn(async () => {
    const { status, body } = responses[Math.min(call, responses.length - 1)]
    call += 1
    return {
      ok: status < 400,
      status,
      json: async () => body,
    } as Response
  })
  vi.stubGlobal('fetch', fetchMock)
  return fetchMock
}

async function signInAsTreasurer(unpaidWarningsBody: unknown) {
  const fetchMock = mockFetchSequence([
    { status: 401, body: { detail: 'Not signed in' } },
    { status: 200, body: { role: 'treasurer', landing: 'club_finances' } },
    { status: 200, body: { funds: 100.0 } },
    { status: 200, body: unpaidWarningsBody },
  ])

  render(<App />)
  await waitFor(() => screen.getByLabelText('Email address'))

  fireEvent.change(screen.getByLabelText('Email address'), {
    target: { value: 'tess@example.com' },
  })
  fireEvent.change(screen.getByLabelText('Password'), {
    target: { value: 'treasurer passphrase' },
  })
  fireEvent.click(screen.getByRole('button', { name: 'Sign in' }))

  await screen.findByRole('heading', { name: 'Club Finances' })
  fireEvent.click(screen.getByRole('button', { name: 'Send email warnings about sessions unpaid for' }))
  return fetchMock
}

describe('Sessions not paid', () => {
  afterEach(() => {
    vi.unstubAllGlobals()
  })

  it('Back returns to Notify Members and sends nothing', async () => {
    const fetchMock = await signInAsTreasurer({
      customers: [{ email: 'cara@example.com', name: 'Cara', owed: 35.0 }],
      message: null,
    })
    await screen.findByText('Cara owes 35.00')
    const callsBeforeBack = fetchMock.mock.calls.length

    fireEvent.click(screen.getByRole('button', { name: 'Back' }))

    await screen.findByRole('heading', { name: 'Club Finances' })
    expect(screen.getByText('Funds: 100.00')).toBeInTheDocument()
    expect(screen.getByRole('button', { name: 'Member Balances' })).toBeInTheDocument()
    expect(screen.getByRole('button', { name: 'Lower Funds' })).toBeInTheDocument()
    expect(fetchMock.mock.calls.length).toBe(callsBeforeBack)
  })

  it('With no Customer owing, the Treasurer is told so and returned', async () => {
    await signInAsTreasurer({ customers: [], message: 'No members have unpaid sessions' })

    await screen.findByText('No members have unpaid sessions')
    fireEvent.click(screen.getByRole('button', { name: 'Back' }))

    await screen.findByRole('heading', { name: 'Club Finances' })
  })
})
