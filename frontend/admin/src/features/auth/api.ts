import { AdminHttpError, isRecord, requestAdmin } from '../../shared/http/admin'

export type SignInInput = { mobile: string; password: string }
export type AuthIssue = 'rejected' | 'invalid' | 'unavailable' | 'expired'
export type Session = { accessToken: string; refreshToken: string }
export type Account = { firstName: string; lastName: string; mobile: string }

function readTokens(pair: unknown): Session {
  if (!isRecord(pair) || typeof pair.access_token !== 'string' || typeof pair.refresh_token !== 'string') {
    throw new AdminHttpError(502)
  }
  return { accessToken: pair.access_token, refreshToken: pair.refresh_token }
}

export async function signIn(input: SignInInput): Promise<Session> {
  const { data: pair } = await requestAdmin('/auth/tokens', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(input),
  })
  return readTokens(pair)
}

export async function rotateSession(refreshToken: string): Promise<Session> {
  const { data } = await requestAdmin('/auth/refresh-tokens', {
    method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ refresh_token: refreshToken }),
  })
  return readTokens(data)
}

export async function readAccount(accessToken: string): Promise<Account> {
  const { data } = await requestAdmin('/account/me', { headers: { Authorization: 'Bearer ' + accessToken } })
  if (!isRecord(data) || typeof data.first_name !== 'string' || typeof data.last_name !== 'string' || typeof data.mobile !== 'string') {
    throw new AdminHttpError(502)
  }
  return { firstName: data.first_name, lastName: data.last_name, mobile: data.mobile }
}

export async function revokeSession(refreshToken: string): Promise<void> {
  await requestAdmin('/auth/refresh-tokens', {
    method: 'DELETE',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ refresh_token: refreshToken }),
  })
}
