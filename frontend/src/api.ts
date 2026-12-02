const BASE = '/api'

export type SignInResult = { role: string; landing: 'main_menu' | 'club_finances' }

export async function fetchMe(): Promise<SignInResult | null> {
  const response = await fetch(`${BASE}/auth/me`, { credentials: 'include' })
  if (response.status === 401) return null
  if (!response.ok) throw new Error('Failed to load session')
  return response.json()
}

export async function signIn(email: string, password: string): Promise<SignInResult> {
  const response = await fetch(`${BASE}/auth/sign-in`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    credentials: 'include',
    body: JSON.stringify({ email, password }),
  })
  const body = await response.json()
  if (!response.ok) {
    throw new Error(body.detail ?? 'Sign-in failed')
  }
  return body
}

export async function signOut(): Promise<void> {
  await fetch(`${BASE}/auth/sign-out`, { method: 'POST', credentials: 'include' })
}

export type SignUpFields = {
  name: string
  email: string
  phone?: string
  password: string
  coachCode?: string
}

export async function signUp(fields: SignUpFields): Promise<string> {
  const response = await fetch(`${BASE}/profiles/sign-up`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      name: fields.name,
      email: fields.email,
      phone: fields.phone || null,
      password: fields.password,
      coach_code: fields.coachCode || null,
    }),
  })
  const body = await response.json()
  if (!response.ok) {
    throw new Error(body.detail ?? 'Could not create the profile')
  }
  return body.message
}

export async function confirmProfile(token: string): Promise<string> {
  const response = await fetch(`${BASE}/profiles/confirm`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ token }),
  })
  const body = await response.json()
  if (!response.ok) {
    throw new Error(body.detail ?? 'Could not confirm your profile')
  }
  return body.message
}

export type DemoAccount = { role: string; name: string; email: string }
export type DemoAccounts = { password: string; accounts: DemoAccount[] }

export async function fetchDemoAccounts(): Promise<DemoAccounts | null> {
  const response = await fetch(`${BASE}/demo/accounts`, { credentials: 'include' })
  if (response.status === 404) return null
  if (!response.ok) return null
  const body = await response.json()
  if (!Array.isArray(body?.accounts) || typeof body?.password !== 'string') return null
  return body
}

export type CreateSessionFields = {
  date: string
  startTime: string
  lengthMinutes: number
  price: number
  overwriteIds?: number[]
}

export type SessionCollision = { id: number; start: string; lengthMinutes: number }

export class SessionCollisionError extends Error {
  canOverwrite: boolean
  collisions: SessionCollision[]

  constructor(message: string, canOverwrite: boolean, collisions: SessionCollision[]) {
    super(message)
    this.canOverwrite = canOverwrite
    this.collisions = collisions
  }
}

export async function createSession(fields: CreateSessionFields): Promise<void> {
  const response = await fetch(`${BASE}/sessions`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    credentials: 'include',
    body: JSON.stringify({
      date: fields.date,
      start_time: fields.startTime,
      length_minutes: fields.lengthMinutes,
      price: fields.price,
      overwrite_ids: fields.overwriteIds,
    }),
  })
  if (response.status === 409) {
    const body = await response.json()
    const detail = body.detail
    throw new SessionCollisionError(
      detail.detail,
      detail.can_overwrite,
      detail.collisions.map((c: { id: number; start: string; length_minutes: number }) => ({
        id: c.id,
        start: c.start,
        lengthMinutes: c.length_minutes,
      })),
    )
  }
  if (!response.ok) {
    const body = await response.json()
    throw new Error(body.detail ?? 'Could not create the session')
  }
}

export async function fetchSessionsAttended(): Promise<number> {
  const response = await fetch(`${BASE}/check-ins/me`, { credentials: 'include' })
  if (!response.ok) throw new Error('Failed to load sessions attended')
  const body = await response.json()
  return body.sessions_attended
}

export type CheckInResult = { price: number; sessionsAttended: number }

export async function checkIn(): Promise<CheckInResult> {
  const response = await fetch(`${BASE}/check-ins`, { method: 'POST', credentials: 'include' })
  const body = await response.json()
  if (!response.ok) {
    throw new Error(body.detail ?? 'Could not check in')
  }
  return { price: body.price, sessionsAttended: body.sessions_attended }
}

export type UnpaidSession = { date: string; cost: number }
export type UnpaidSessionsSummary = { sessions: UnpaidSession[]; total: number; message: string | null }
export type PayResult = UnpaidSessionsSummary & { paid: boolean }

export async function fetchUnpaidSessions(): Promise<UnpaidSessionsSummary> {
  const response = await fetch(`${BASE}/payments/unpaid`, { credentials: 'include' })
  if (!response.ok) throw new Error('Could not load unpaid sessions')
  return response.json()
}

export async function payUnpaidSessions(total: number): Promise<PayResult> {
  const response = await fetch(`${BASE}/payments/pay`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    credentials: 'include',
    body: JSON.stringify({ total }),
  })
  if (!response.ok) {
    const body = await response.json()
    throw new Error(body.detail ?? 'Could not pay')
  }
  return response.json()
}

export type UpcomingSession = { id: number; start: string; lengthMinutes: number; price: number }

export async function fetchUpcomingSessions(): Promise<UpcomingSession[]> {
  const response = await fetch(`${BASE}/sessions`, { credentials: 'include' })
  if (!response.ok) throw new Error('Could not load sessions')
  const body = await response.json()
  return body.map((s: { id: number; start: string; length_minutes: number; price: number }) => ({
    id: s.id,
    start: s.start,
    lengthMinutes: s.length_minutes,
    price: s.price,
  }))
}

export type TeamView = { sessionStart: string; sessionEnd: string; players: string[] }

export async function fetchTeamView(): Promise<TeamView | null> {
  const response = await fetch(`${BASE}/team`, { credentials: 'include' })
  if (response.status === 404) return null
  if (!response.ok) throw new Error('Could not load the team')
  const body = await response.json()
  return { sessionStart: body.session_start, sessionEnd: body.session_end, players: body.players }
}

export async function fetchFunds(): Promise<number> {
  const response = await fetch(`${BASE}/finances`, { credentials: 'include' })
  if (!response.ok) throw new Error('Could not load the club funds')
  const body = await response.json()
  return body.funds
}

export type MemberBalance = { name: string; owed: number }

export async function fetchMemberBalances(): Promise<{
  balances: MemberBalance[]
  message: string | null
}> {
  const response = await fetch(`${BASE}/finances/balances`, { credentials: 'include' })
  if (!response.ok) throw new Error('Could not load member balances')
  const body = await response.json()
  return { balances: body.balances, message: body.message ?? null }
}

export type LowerFundsResult = { withdrawn: boolean; funds: number; message: string | null }

export async function lowerFunds(
  amount: string,
  note: string,
  fundsSeen: number,
): Promise<LowerFundsResult> {
  const response = await fetch(`${BASE}/finances/withdraw`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    credentials: 'include',
    body: JSON.stringify({ amount, note: note || null, funds_seen: fundsSeen }),
  })
  if (!response.ok) {
    const body = await response.json()
    throw new Error(body.detail ?? 'Could not lower the funds')
  }
  const body = await response.json()
  return { withdrawn: body.withdrawn, funds: body.funds, message: body.message ?? null }
}

export type UnpaidWarningCustomer = { email: string; name: string; owed: number }

export type UnpaidWarnings = { customers: UnpaidWarningCustomer[]; message: string | null }

export async function fetchUnpaidWarnings(): Promise<UnpaidWarnings> {
  const response = await fetch(`${BASE}/notifications/unpaid-warnings`, { credentials: 'include' })
  if (!response.ok) throw new Error('Could not load the unpaid list')
  return response.json()
}

export async function sendUnpaidWarnings(): Promise<void> {
  const response = await fetch(`${BASE}/notifications/unpaid-warnings/send`, {
    method: 'POST',
    credentials: 'include',
  })
  if (!response.ok) {
    const body = await response.json()
    throw new Error(body.detail ?? 'Could not send warnings')
  }
}

export type SendNoticesResult = { message: string | null }

async function sendSessionNotices(kind: 'created' | 'deleted'): Promise<SendNoticesResult> {
  const response = await fetch(`${BASE}/notifications/session-notices/${kind}/send`, {
    method: 'POST',
    credentials: 'include',
  })
  const body = await response.json()
  if (!response.ok) {
    throw new Error(body.detail ?? 'Could not send notices')
  }
  return { message: body.message ?? null }
}

export function sendSessionCreatedNotices(): Promise<SendNoticesResult> {
  return sendSessionNotices('created')
}

export function sendSessionDeletedNotices(): Promise<SendNoticesResult> {
  return sendSessionNotices('deleted')
}

export async function deleteSessions(sessionIds: number[]): Promise<void> {
  const response = await fetch(`${BASE}/sessions`, {
    method: 'DELETE',
    headers: { 'Content-Type': 'application/json' },
    credentials: 'include',
    body: JSON.stringify({ session_ids: sessionIds }),
  })
  if (!response.ok) {
    const body = await response.json()
    const detail = typeof body.detail === 'string' ? body.detail : body.detail?.detail
    throw new Error(detail ?? 'Could not delete the sessions')
  }
}
