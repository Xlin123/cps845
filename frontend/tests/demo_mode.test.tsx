import { fireEvent, render, screen, waitFor } from '@testing-library/react'
import { afterEach, describe, expect, it, vi } from 'vitest'
import App from '../src/App'

function mockFetchSequence(responses: Array<{ status: number; body: unknown }>) {
  let call = 0
  const fetchMock = vi.fn<(url: string, init?: RequestInit) => Promise<Response>>(async () => {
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

const DEMO_ACCOUNTS_BODY = {
  password: 'demo passphrase 2026',
  accounts: [
    { role: 'treasurer', name: 'Tess Treasurer', email: 'tess@example.com' },
    { role: 'coach', name: 'Colm Coach', email: 'colm@example.com' },
  ],
}

describe('Demo mode', () => {
  afterEach(() => {
    vi.unstubAllGlobals()
  })

  it('The sign-in screen offers each demo account', async () => {
    mockFetchSequence([
      { status: 401, body: { detail: 'Not signed in' } },
      { status: 200, body: DEMO_ACCOUNTS_BODY },
    ])

    render(<App />)
    await waitFor(() => screen.getByLabelText('Email address'))

    await screen.findByRole('button', { name: 'Sign in as Tess Treasurer (treasurer)' })
    expect(
      screen.getByRole('button', { name: 'Sign in as Colm Coach (coach)' }),
    ).toBeInTheDocument()
  })

  it('A demo button signs in through the normal sign-in', async () => {
    const fetchMock = mockFetchSequence([
      { status: 401, body: { detail: 'Not signed in' } },
      { status: 200, body: DEMO_ACCOUNTS_BODY },
      { status: 200, body: { role: 'treasurer', landing: 'club_finances' } },
      { status: 200, body: { funds: 100.0 } },
    ])

    render(<App />)
    await waitFor(() => screen.getByLabelText('Email address'))
    await screen.findByRole('button', { name: 'Sign in as Tess Treasurer (treasurer)' })

    fireEvent.click(screen.getByRole('button', { name: 'Sign in as Tess Treasurer (treasurer)' }))

    await screen.findByRole('heading', { name: 'Club Finances' })
    const signInCall = fetchMock.mock.calls.find(([url]) => url === '/api/auth/sign-in')
    expect(signInCall).toBeDefined()
    expect(JSON.parse(signInCall![1]!.body as string)).toEqual({
      email: 'tess@example.com',
      password: 'demo passphrase 2026',
    })
  })
})
