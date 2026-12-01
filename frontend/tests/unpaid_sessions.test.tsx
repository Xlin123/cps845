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

async function signInAsCustomer(unpaidBody: unknown) {
  const fetchMock = mockFetchSequence([
    { status: 401, body: { detail: 'Not signed in' } },
    { status: 200, body: { role: 'customer', landing: 'main_menu' } },
    { status: 200, body: { sessions_attended: 4 } },
    { status: 200, body: unpaidBody },
  ])

  render(<App />)
  await waitFor(() => screen.getByLabelText('Email address'))

  fireEvent.change(screen.getByLabelText('Email address'), {
    target: { value: 'cara@example.com' },
  })
  fireEvent.change(screen.getByLabelText('Password'), { target: { value: 'customer passphrase' } })
  fireEvent.click(screen.getByRole('button', { name: 'Sign in' }))

  await screen.findByRole('button', { name: 'Unpaid Sessions' })
  fireEvent.click(screen.getByRole('button', { name: 'Unpaid Sessions' }))
  return fetchMock
}

async function signInAsCoach() {
  mockFetchSequence([
    { status: 401, body: { detail: 'Not signed in' } },
    { status: 200, body: { role: 'coach', landing: 'main_menu' } },
    { status: 200, body: { sessions_attended: 0 } },
  ])

  render(<App />)
  await waitFor(() => screen.getByLabelText('Email address'))

  fireEvent.change(screen.getByLabelText('Email address'), {
    target: { value: 'colm@example.com' },
  })
  fireEvent.change(screen.getByLabelText('Password'), { target: { value: 'coach passphrase' } })
  fireEvent.click(screen.getByRole('button', { name: 'Sign in' }))

  await screen.findByRole('heading', { name: 'Main menu' })
}

describe('Unpaid Sessions', () => {
  afterEach(() => {
    vi.unstubAllGlobals()
  })

  it('A Customer with nothing owed is told so and returned to the main menu', async () => {
    await signInAsCustomer({ sessions: [], total: 0, message: 'You have no unpaid sessions' })

    await screen.findByText('You have no unpaid sessions')

    fireEvent.click(screen.getByRole('button', { name: 'Back' }))

    await screen.findByRole('heading', { name: 'Main menu' })
  })

  it('shows each unpaid session and the total owed', async () => {
    await signInAsCustomer({
      sessions: [
        { date: '2026-12-03', cost: 15.0 },
        { date: '2026-12-05', cost: 20.0 },
      ],
      total: 35.0,
      message: null,
    })

    await screen.findByText('2026-12-03')
    expect(screen.getByText('2026-12-05')).toBeInTheDocument()
    expect(screen.getByText('Total owed: 35.00')).toBeInTheDocument()
  })

  it('Pay sends the total seen and shows nothing owed on success', async () => {
    const fetchMock = await signInAsCustomer({
      sessions: [{ date: '2026-12-03', cost: 15.0 }],
      total: 15.0,
      message: null,
    })
    await screen.findByText('2026-12-03')
    fetchMock.mockImplementationOnce(
      async () =>
        ({
          ok: true,
          status: 200,
          json: async () => ({
            paid: true,
            sessions: [],
            total: 0,
            message: 'You have no unpaid sessions',
          }),
        }) as Response,
    )

    fireEvent.click(screen.getByRole('button', { name: 'Pay' }))

    await screen.findByText('You have no unpaid sessions')
    const [, lastCallInit] = fetchMock.mock.calls.at(-1) as unknown as [string, RequestInit]
    expect(JSON.parse(lastCallInit.body as string)).toEqual({ total: 15.0 })
  })

  it('shows the changed-total message and the refreshed summary', async () => {
    const fetchMock = await signInAsCustomer({
      sessions: [{ date: '2026-12-03', cost: 15.0 }],
      total: 15.0,
      message: null,
    })
    await screen.findByText('2026-12-03')
    fetchMock.mockImplementationOnce(
      async () =>
        ({
          ok: true,
          status: 200,
          json: async () => ({
            paid: false,
            sessions: [
              { date: '2026-12-03', cost: 15.0 },
              { date: '2026-12-10', cost: 20.0 },
            ],
            total: 35.0,
            message: 'What you owe has changed',
          }),
        }) as Response,
    )

    fireEvent.click(screen.getByRole('button', { name: 'Pay' }))

    await screen.findByText('What you owe has changed')
    expect(screen.getByText('Total owed: 35.00')).toBeInTheDocument()
    expect(screen.getByText('2026-12-10')).toBeInTheDocument()
  })

  it('Unpaid Sessions is offered to a Customer only', async () => {
    await signInAsCoach()

    expect(screen.queryByRole('button', { name: 'Unpaid Sessions' })).not.toBeInTheDocument()
  })
})
