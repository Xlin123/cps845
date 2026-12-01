import { vi } from 'vitest'

export function mockFetchSequence(responses: Array<{ status: number; body: unknown }>) {
  let call = 0
  const fetchMock = vi.fn(async (url: string) => {
    if (url === '/api/demo/accounts') {
      return { ok: false, status: 404, json: async () => ({}) } as Response
    }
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
