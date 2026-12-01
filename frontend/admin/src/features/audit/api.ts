import { AdminHttpError, isRecord } from '../../shared/http/admin'
import type { AdminRequest } from '../../shared/http/admin'
import { isDate, isId, pageQuery, readPage } from '../../shared/http/pages'

function readEvent(data: unknown) {
  if (!isRecord(data) || !isId(data.id) || !isId(data.actor_id) || !isDate(data.created_at)
    || typeof data.action !== 'string' || typeof data.target_id !== 'string') throw new AdminHttpError(502)
  return { id: data.id, actor: data.actor_id, action: data.action, target: data.target_id, at: data.created_at }
}

export type AuditFilter = { q: string; actor: string; action: string }
export function createAuditGateway(request: AdminRequest) {
  return {
    async list(filter: AuditFilter, page: number, signal: AbortSignal) {
      const query = pageQuery(page)
      if (filter.q) query.set('q', filter.q)
      if (filter.action) query.set('action', filter.action)
      if (filter.actor && !/^[1-9]\d*$/.test(filter.actor)) throw new AdminHttpError(400)
      const path: `/${string}` = filter.actor ? `/users/${filter.actor}/audit` : '/audit'
      return readPage(await request(`${path}?${query}`, { signal }), readEvent)
    },
  }
}
export type AuditGateway = ReturnType<typeof createAuditGateway>
