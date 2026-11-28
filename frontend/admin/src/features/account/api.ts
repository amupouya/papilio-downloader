import { AdminHttpError, isRecord } from '../../shared/http/admin'
import type { AdminRequest } from '../../shared/http/admin'
import { isDate, pageQuery, readPage } from '../../shared/http/pages'

function readProfile(data: unknown) {
  if (!isRecord(data) || typeof data.first_name !== 'string' || typeof data.last_name !== 'string' || typeof data.mobile !== 'string') throw new AdminHttpError(502)
  return { firstName: data.first_name, lastName: data.last_name, mobile: data.mobile }
}

function readSession(data: unknown) {
  if (!isRecord(data) || typeof data.id !== 'string' || typeof data.current !== 'boolean' || !isDate(data.last_seen_at)
    || !isDate(data.expires_at) || (data.user_agent !== null && typeof data.user_agent !== 'string')) throw new AdminHttpError(502)
  return { id: data.id, current: data.current, lastSeen: data.last_seen_at, expires: data.expires_at, agent: data.user_agent }
}

export function createAccountGateway(request: AdminRequest) {
  return {
    async profile(signal: AbortSignal) {
      return readProfile((await request('/account/me', { signal })).data)
    },
    async saveProfile(firstName: string, lastName: string, signal: AbortSignal) {
      const { data } = await request('/account/me', {
        method: 'PATCH', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ first_name: firstName, last_name: lastName }), signal,
      })
      return readProfile(data)
    },
    async changePassword(current: string, next: string, signal: AbortSignal) {
      await request('/account/me/password', {
        method: 'PATCH', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ current_password: current, password: next }), signal,
      })
    },
    async sessions(_: undefined, page: number, signal: AbortSignal) {
      return readPage(await request(`/account/me/sessions?${pageQuery(page)}`, { signal }), readSession)
    },
    async closeSession(id: string, signal: AbortSignal) {
      await request(`/account/me/sessions/${encodeURIComponent(id)}`, { method: 'DELETE', signal })
    },
    async closeOthers(signal: AbortSignal) {
      await request('/account/me/sessions', { method: 'DELETE', signal })
    },
  }
}
export type AccountGateway = ReturnType<typeof createAccountGateway>
export type AccountSessionRecord = ReturnType<typeof readSession>
