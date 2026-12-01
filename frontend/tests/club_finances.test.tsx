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

async function signInAsTreasurer(...afterSignIn: Array<{ status: number; body: unknown }>) {
  mockFetchSequence([
    { status: 401, body: { detail: 'Not signed in' } },
    { status: 200, body: { role: 'treasurer', landing: 'club_finances' } },
    ...afterSignIn,
  ])

  render(<App />)
  await waitFor(() => screen.getByLabelText('Email address'))

  fireEvent.change(screen.getByLabelText('Email address'), {
    target: { value: 'tess@example.com' },
  })
  fireEvent.change(screen.getByLabelText('Password'), { target: { value: 'treasurer passphrase' } })
  fireEvent.click(screen.getByRole('button', { name: 'Sign in' }))

  await screen.findByRole('heading', { name: 'Club Finances' })
}

describe('Club Finances', () => {
  afterEach(() => {
    vi.unstubAllGlobals()
  })

  it('The Treasurer sees the club’s funds and the two buttons', async () => {
    await signInAsTreasurer({ status: 200, body: { funds: 100.0 } })

    await screen.findByText('Funds: 100.00')
    expect(screen.getByRole('button', { name: 'Member Balances' })).toBeInTheDocument()
    expect(screen.getByRole('button', { name: 'Lower Funds' })).toBeInTheDocument()
  })

  it('Member Balances lists each Customer and what they owe', async () => {
    await signInAsTreasurer(
      { status: 200, body: { funds: 100.0 } },
      {
        status: 200,
        body: {
          balances: [
            { name: 'Cara', owed: 35.0 },
            { name: 'Carl', owed: 0.0 },
          ],
          message: null,
        },
      },
    )

    fireEvent.click(screen.getByRole('button', { name: 'Member Balances' }))

    await screen.findByText('Cara owing 35.00')
    expect(screen.getByText('Carl owing 0.00')).toBeInTheDocument()
  })

  it('Member Balances with no Customers says so and goes back', async () => {
    await signInAsTreasurer(
      { status: 200, body: { funds: 100.0 } },
      { status: 200, body: { balances: [], message: 'There are no members yet' } },
    )

    fireEvent.click(screen.getByRole('button', { name: 'Member Balances' }))

    await screen.findByText('There are no members yet')
    expect(screen.getByRole('heading', { name: 'Club Finances' })).toBeInTheDocument()
  })

  it('Exit on Member Balances returns to Club Finances', async () => {
    await signInAsTreasurer(
      { status: 200, body: { funds: 100.0 } },
      { status: 200, body: { balances: [{ name: 'Cara', owed: 35.0 }], message: null } },
    )

    fireEvent.click(screen.getByRole('button', { name: 'Member Balances' }))
    await screen.findByRole('heading', { name: 'Member Balances' })

    fireEvent.click(screen.getByRole('button', { name: 'Exit' }))

    await screen.findByRole('heading', { name: 'Club Finances' })
  })

  it('Exit on Lower Funds returns to Club Finances without a change', async () => {
    await signInAsTreasurer({ status: 200, body: { funds: 100.0 } })
    await screen.findByText('Funds: 100.00')

    fireEvent.click(screen.getByRole('button', { name: 'Lower Funds' }))
    await screen.findByRole('heading', { name: 'Lower Funds' })

    fireEvent.click(screen.getByRole('button', { name: 'Exit' }))

    await screen.findByRole('heading', { name: 'Club Finances' })
    expect(screen.getByText('Funds: 100.00')).toBeInTheDocument()
  })
})
