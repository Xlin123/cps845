import { fireEvent, render, screen, waitFor } from '@testing-library/react'
import { afterEach, describe, expect, it, vi } from 'vitest'
import App from '../src/App'
import { mockFetchSequence } from './mock_fetch'

async function signInAsCoach(teamBody: unknown, teamStatus = 200) {
  const fetchMock = mockFetchSequence([
    { status: 401, body: { detail: 'Not signed in' } },
    { status: 200, body: { role: 'coach', landing: 'main_menu' } },
    { status: 200, body: { sessions_attended: 0 } },
    { status: teamStatus, body: teamBody },
  ])

  render(<App />)
  await waitFor(() => screen.getByLabelText('Email address'))

  fireEvent.change(screen.getByLabelText('Email address'), {
    target: { value: 'colm@example.com' },
  })
  fireEvent.change(screen.getByLabelText('Password'), { target: { value: 'coach passphrase' } })
  fireEvent.click(screen.getByRole('button', { name: 'Sign in' }))

  await screen.findByRole('button', { name: 'Team' })
  fireEvent.click(screen.getByRole('button', { name: 'Team' }))
  return fetchMock
}

describe('Team view', () => {
  afterEach(() => {
    vi.unstubAllGlobals()
  })

  it('Players beyond six are listed as more', async () => {
    await signInAsCoach({
      session_start: '2026-12-03T23:00:00+00:00',
      session_end: '2026-12-04T00:00:00+00:00',
      players: ['Cara', 'Carl', 'Cleo', 'Dana', 'Eli', 'Fay', 'Gus'],
    })

    await screen.findByText('6 of 6 checked in')
    expect(screen.getByText('+1 more: Gus')).toBeInTheDocument()
  })

  it('With no session in progress the Coach is told so', async () => {
    await signInAsCoach({ detail: 'There is no session in progress right now' }, 404)

    await screen.findByText('There is no session in progress right now')
  })

  it('Back returns to the main menu', async () => {
    const fetchMock = await signInAsCoach({
      session_start: '2026-12-03T23:00:00+00:00',
      session_end: '2026-12-04T00:00:00+00:00',
      players: ['Cara'],
    })
    await screen.findByText('1 of 6 checked in')

    fireEvent.click(screen.getByRole('button', { name: 'Back' }))

    await screen.findByRole('heading', { name: 'Main menu' })
    expect(fetchMock).toHaveBeenCalled()
  })

  it('A player who checks in while the view is open appears on Refresh', async () => {
    const fetchMock = await signInAsCoach({
      session_start: '2026-12-03T23:00:00+00:00',
      session_end: '2026-12-04T00:00:00+00:00',
      players: ['Cara'],
    })
    await screen.findByText('1 of 6 checked in')

    fetchMock.mockImplementationOnce(
      async () =>
        ({
          ok: true,
          status: 200,
          json: async () => ({
            session_start: '2026-12-03T23:00:00+00:00',
            session_end: '2026-12-04T00:00:00+00:00',
            players: ['Cara', 'Carl'],
          }),
        }) as Response,
    )

    fireEvent.click(screen.getByRole('button', { name: 'Refresh' }))

    await screen.findByText('2 of 6 checked in')
  })
})
