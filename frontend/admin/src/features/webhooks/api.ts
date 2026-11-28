import { AdminHttpError, isRecord } from '../../shared/http/admin'
import type { AdminRequest } from '../../shared/http/admin'
import type { WebhookChange, WebhookGateway, WebhookObservation } from './contracts'

function path(botId: number): `/telegram/bots/${number}/webhook` {
  return `/telegram/bots/${botId}/webhook`
}

function isCount(value: unknown): value is number {
  return typeof value === 'number' && Number.isSafeInteger(value) && value >= 0
}

function readObservation(data: unknown): WebhookObservation {
  if (!isRecord(data)
    || typeof data.registered !== 'boolean'
    || (data.host !== null && typeof data.host !== 'string')
    || !isCount(data.pending_updates)
    || (data.allowed_updates !== null && (!Array.isArray(data.allowed_updates)
      || !data.allowed_updates.every((update: unknown) => typeof update === 'string')))
    || (data.max_connections !== null && !isCount(data.max_connections))
    || (data.last_error_at !== null && (typeof data.last_error_at !== 'string'
      || Number.isNaN(Date.parse(data.last_error_at))))) {
    throw new AdminHttpError(502)
  }
  return {
    registered: data.registered,
    host: data.host,
    pendingUpdates: data.pending_updates,
    allowedUpdates: data.allowed_updates,
    maxConnections: data.max_connections,
    lastErrorAt: data.last_error_at,
  }
}

function readChange(data: unknown): WebhookChange {
  if (!isRecord(data) || !isCount(data.id) || data.id === 0) throw new AdminHttpError(502)
  const { status } = data
  if (status !== 'queued' && status !== 'running' && status !== 'applied'
    && status !== 'rejected' && status !== 'unconfirmed') throw new AdminHttpError(502)
  return { id: data.id, status }
}

function readAcceptance(data: unknown): WebhookChange {
  const change = readChange(data)
  if (change.status !== 'queued') throw new AdminHttpError(502)
  return change
}

export function createWebhookGateway(request: AdminRequest): WebhookGateway {
  return {
    async observe(botId) {
      const response = await request(path(botId))
      return readObservation(response.data)
    },
    async change(botId, id) {
      const response = await request(`${path(botId)}/changes/${id}`)
      const change = readChange(response.data)
      if (change.id !== id) throw new AdminHttpError(502)
      return change
    },
    async registerInbox(botId, baseUrl) {
      const response = await request(`${path(botId)}/inbox`, {
        method: 'PUT',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ base_url: baseUrl }),
      })
      return readAcceptance(response.data)
    },
    async registerExternal(botId, input) {
      const response = await request(path(botId), {
        method: 'PUT', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(input),
      })
      return readAcceptance(response.data)
    },
    async remove(botId) {
      const response = await request(path(botId), { method: 'DELETE' })
      return readAcceptance(response.data)
    },
  }
}
