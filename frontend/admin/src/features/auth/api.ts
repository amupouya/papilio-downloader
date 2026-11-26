export type SignInInput = { mobile: string; password: string }
export type AuthIssue = 'rejected' | 'invalid' | 'unavailable'
export type Session = { accessToken: string; refreshToken: string }
export type Account = { firstName: string; lastName: string; mobile: string }

export class AuthError extends Error {
  constructor(readonly issue: AuthIssue) {
    super(issue)
  }
}

function isObject(value: unknown): value is Record<string, unknown> {
  return typeof value === 'object' && value !== null
}

async function request(path: string, init?: RequestInit): Promise<unknown> {
  const response = await fetch('/api/admin' + path, {
    cache: 'no-store',
    signal: AbortSignal.timeout(12_000),
    ...init,
  })
  if (response.status === 401 || response.status === 403) throw new AuthError('rejected')
  if (response.status === 422) throw new AuthError('invalid')
  if (!response.ok) throw new AuthError('unavailable')

  const envelope: unknown = await response.json()
  if (!isObject(envelope) || envelope.success !== true) throw new AuthError('unavailable')
  return envelope.data
}

export async function signIn(input: SignInInput): Promise<Session> {
  const pair = await request('/auth/tokens', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(input),
  })
  if (!isObject(pair) || typeof pair.access_token !== 'string' || typeof pair.refresh_token !== 'string') {
    throw new AuthError('unavailable')
  }
  return { accessToken: pair.access_token, refreshToken: pair.refresh_token }
}

export async function readAccount(accessToken: string): Promise<Account> {
  const data = await request('/account/me', { headers: { Authorization: 'Bearer ' + accessToken } })
  if (!isObject(data) || typeof data.first_name !== 'string' || typeof data.last_name !== 'string' || typeof data.mobile !== 'string') {
    throw new AuthError('unavailable')
  }
  return { firstName: data.first_name, lastName: data.last_name, mobile: data.mobile }
}

export async function revokeSession(refreshToken: string): Promise<void> {
  await request('/auth/refresh-tokens', {
    method: 'DELETE',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ refresh_token: refreshToken }),
  })
}
