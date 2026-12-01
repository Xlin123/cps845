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

async function signIn(
  role: 'coach' | 'treasurer' | 'customer',
  email: string,
  landingBody: unknown,
) {
  const fetchMock = mockFetchSequence([
    { status: 401, body: { detail: 'Not signed in' } },
    { status: 200, body: { role, landing: role === 'treasurer' ? 'club_finances' : 'main_menu' } },
    { status: 200, body: landingBody },
  ])

  render(<App />)
  await waitFor(() => screen.getByLabelText('Email address'))

  fireEvent.change(screen.getByLabelText('Email address'), { target: { value: email } })
  fireEvent.change(screen.getByLabelText('Password'), {
    target: { value: `${role} passphrase` },
  })
  fireEvent.click(screen.getByRole('button', { name: 'Sign in' }))

  await screen.findByRole('heading', { name: role === 'treasurer' ? 'Club Finances' : 'Main menu' })
  fireEvent.click(screen.getByRole('button', { name: 'Notify Members' }))
  await screen.findByRole('heading', { name: 'Notify Members' })
  return fetchMock
}

describe('Notify Members', () => {
  afterEach(() => {
    vi.unstubAllGlobals()
  })

  it('Notify Members shows the three options', async () => {
    await signIn('coach', 'colm@example.com', { sessions_attended: 0 })

    expect(
      screen.getByRole('button', { name: 'Send email warnings about sessions unpaid for' }),
    ).toBeInTheDocument()
    expect(
      screen.getByRole('button', { name: 'Send email notifications about sessions created' }),
    ).toBeInTheDocument()
    expect(
      screen.getByRole('button', { name: 'Send email notifications about sessions deleted' }),
    ).toBeInTheDocument()
  })

  it("The Treasurer's option opens Sessions not paid", async () => {
    const fetchMock = await signIn('treasurer', 'tess@example.com', { funds: 100.0 })
    fetchMock.mockImplementationOnce(
      async () =>
        ({
          ok: true,
          status: 200,
          json: async () => ({
            customers: [{ email: 'cara@example.com', name: 'Cara', owed: 15.0 }],
            message: null,
          }),
        }) as Response,
    )

    fireEvent.click(
      screen.getByRole('button', { name: 'Send email warnings about sessions unpaid for' }),
    )

    await screen.findByText('Cara owes 15.00')
  })

  it.each([
    { role: 'coach' as const, email: 'colm@example.com', option: 'Send email warnings about sessions unpaid for' },
    {
      role: 'treasurer' as const,
      email: 'tess@example.com',
      option: 'Send email notifications about sessions created',
    },
    {
      role: 'treasurer' as const,
      email: 'tess@example.com',
      option: 'Send email notifications about sessions deleted',
    },
    { role: 'customer' as const, email: 'cara@example.com', option: 'Send email warnings about sessions unpaid for' },
    {
      role: 'customer' as const,
      email: 'cara@example.com',
      option: 'Send email notifications about sessions created',
    },
    {
      role: 'customer' as const,
      email: 'cara@example.com',
      option: 'Send email notifications about sessions deleted',
    },
  ])(
    'An option the role does not allow asks the member to choose again',
    async ({ role, email, option }) => {
      const fetchMock = await signIn(role, email, { sessions_attended: 0, funds: 0 })
      const callsBeforeChoice = fetchMock.mock.calls.length

      fireEvent.click(screen.getByRole('button', { name: option }))

      await screen.findByText('You do not have permission to do that')
      expect(screen.getByRole('button', { name: option })).toBeInTheDocument()
      expect(fetchMock.mock.calls.length).toBe(callsBeforeChoice)
    },
  )
})
