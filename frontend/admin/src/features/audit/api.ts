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
      if (filter.actor) query.set('actor_id', filter.actor)
      if (filter.action) query.set('action', filter.action)
      const { data, meta } = await request(`/audit?${query}`, { signal })
      if (!isRecord(meta)) throw new AdminHttpError(502)
      return readPage({ data, meta: meta.pager }, readEvent)
    },
  }
}
export type AuditGateway = ReturnType<typeof createAuditGateway>
