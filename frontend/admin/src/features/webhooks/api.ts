import { AdminHttpError, isRecord } from '../../shared/http/admin'
import type { AdminRequest } from '../../shared/http/admin'
import type { WebhookGateway, WebhookObservation } from './contracts'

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

export function createWebhookGateway(request: AdminRequest): WebhookGateway {
  return {
    async observe(botId) {
      const response = await request(path(botId))
      return readObservation(response.data)
    },
    async registerInbox(botId, baseUrl) {
      await request(`${path(botId)}/inbox`, {
        method: 'PUT',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ base_url: baseUrl }),
      })
    },
    async remove(botId) {
      await request(path(botId), { method: 'DELETE' })
    },
  }
}
