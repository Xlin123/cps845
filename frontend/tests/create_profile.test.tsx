import { fireEvent, render, screen, waitFor } from '@testing-library/react'
import { afterEach, describe, expect, it, vi } from 'vitest'
import App from '../src/App'

function mockFetch(handler: (url: string, init?: RequestInit) => { status: number; body: unknown }) {
  const fetchMock = vi.fn(async (url: string, init?: RequestInit) => {
    if (url.endsWith('/demo/accounts')) {
      return { ok: false, status: 404, json: async () => ({}) } as Response
    }
    const { status, body } = handler(url, init)
    return {
      ok: status < 400,
      status,
      json: async () => body,
    } as Response
  })
  vi.stubGlobal('fetch', fetchMock)
  return fetchMock
}

describe('Create Profile', () => {
  afterEach(() => {
    vi.unstubAllGlobals()
  })

  it('sends the name, email, phone, password and coach code to sign-up', async () => {
    const fetchMock = mockFetch((url) => {
      if (url.endsWith('/auth/me')) return { status: 401, body: { detail: 'Not signed in' } }
      if (url.endsWith('/profiles/sign-up')) {
        return { status: 200, body: { message: 'Check your email for a confirmation link' } }
      }
      throw new Error(`unexpected request to ${url}`)
    })

    render(<App />)
    await waitFor(() => screen.getByRole('button', { name: 'Sign in' }))
    fireEvent.click(screen.getByRole('button', { name: 'Create a profile' }))
    await screen.findByRole('heading', { name: 'Create a profile' })

    fireEvent.change(screen.getByLabelText('Name'), { target: { value: 'Cara Diaz' } })
    fireEvent.change(screen.getByLabelText('Email address'), {
      target: { value: 'cara@example.com' },
    })
    fireEvent.change(screen.getByLabelText('Phone number'), {
      target: { value: '416-555-0101' },
    })
    fireEvent.change(screen.getByLabelText('Password'), {
      target: { value: 'correct horse battery' },
    })
    fireEvent.change(screen.getByLabelText('Coach code (optional)'), {
      target: { value: 'TEST-COACH-CODE' },
    })
    fireEvent.click(screen.getByRole('button', { name: 'Create a profile' }))

    await screen.findByText('Check your email for a confirmation link')

    const signUpCall = fetchMock.mock.calls.find(([url]) => (url as string).endsWith('/profiles/sign-up'))
    expect(signUpCall).toBeDefined()
    const body = JSON.parse((signUpCall![1] as RequestInit).body as string)
    expect(body).toEqual({
      name: 'Cara Diaz',
      email: 'cara@example.com',
      phone: '416-555-0101',
      password: 'correct horse battery',
      coach_code: 'TEST-COACH-CODE',
    })
  })

  it('shows the backend field error beside the field it is about', async () => {
    mockFetch((url) => {
      if (url.endsWith('/auth/me')) return { status: 401, body: { detail: 'Not signed in' } }
      if (url.endsWith('/profiles/sign-up')) {
        return { status: 422, body: { detail: 'Enter a valid email address' } }
      }
      throw new Error(`unexpected request to ${url}`)
    })

    render(<App />)
    await waitFor(() => screen.getByRole('button', { name: 'Sign in' }))
    fireEvent.click(screen.getByRole('button', { name: 'Create a profile' }))
    await screen.findByRole('heading', { name: 'Create a profile' })

    fireEvent.change(screen.getByLabelText('Name'), { target: { value: 'Cara Diaz' } })
    fireEvent.change(screen.getByLabelText('Email address'), {
      target: { value: 'cara.example.com' },
    })
    fireEvent.change(screen.getByLabelText('Phone number'), {
      target: { value: '416-555-0101' },
    })
    fireEvent.change(screen.getByLabelText('Password'), {
      target: { value: 'correct horse battery' },
    })
    fireEvent.click(screen.getByRole('button', { name: 'Create a profile' }))

    const error = await screen.findByRole('alert')
    expect(error).toHaveTextContent('Enter a valid email address')
  })
})

describe('Confirm Profile', () => {
  afterEach(() => {
    vi.unstubAllGlobals()
    window.history.pushState({}, '', '/')
  })

  it('confirms the profile and offers a link to sign in', async () => {
    window.history.pushState({}, '', '/confirm?token=good-token')
    mockFetch((url) => {
      if (url.endsWith('/profiles/confirm')) {
        return { status: 200, body: { message: 'Your profile is confirmed' } }
      }
      throw new Error(`unexpected request to ${url}`)
    })

    render(<App />)

    await screen.findByText('Your profile is confirmed')
    expect(screen.getByRole('link', { name: 'Sign in' })).toBeInTheDocument()
  })

  it('shows the backend error for a used or expired link', async () => {
    window.history.pushState({}, '', '/confirm?token=bad-token')
    mockFetch((url) => {
      if (url.endsWith('/profiles/confirm')) {
        return { status: 422, body: { detail: 'This link has already been used or has expired' } }
      }
      throw new Error(`unexpected request to ${url}`)
    })

    render(<App />)

    const error = await screen.findByRole('alert')
    expect(error).toHaveTextContent('This link has already been used or has expired')
  })
})
