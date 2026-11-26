import { AdminHttpError, isRecord } from '../../shared/http/admin'
import type { AdminRequest } from '../../shared/http/admin'
import type { Bot, BotGateway, BotPage } from './contracts'

const path = '/telegram/bots'

function isCount(value: unknown): value is number {
  return typeof value === 'number' && Number.isSafeInteger(value) && value >= 0
}

function readBot(data: unknown): Bot {
  if (!isRecord(data)
    || !isCount(data.id) || !isCount(data.telegram_id)
    || typeof data.name !== 'string'
    || (data.username !== null && typeof data.username !== 'string')
    || (data.connected !== null && typeof data.connected !== 'boolean')
    || typeof data.checked_at !== 'string' || Number.isNaN(Date.parse(data.checked_at))) {
    throw new AdminHttpError(502)
  }
  return {
    id: data.id,
    telegramId: data.telegram_id,
    name: data.name,
    username: data.username,
    connected: data.connected,
    checkedAt: data.checked_at,
  }
}

function readPage(data: unknown, meta: unknown): BotPage {
  if (!Array.isArray(data) || !isRecord(meta)
    || !isCount(meta.total_items) || !isCount(meta.total_pages)
    || typeof meta.has_prev !== 'boolean' || typeof meta.has_next !== 'boolean') {
    throw new AdminHttpError(502)
  }
  return {
    bots: data.map(readBot),
    total: meta.total_items,
    pages: meta.total_pages,
    hasPrevious: meta.has_prev,
    hasNext: meta.has_next,
  }
}

export function createBotGateway(request: AdminRequest): BotGateway {
  return {
    async list(page) {
      const query = new URLSearchParams({ page: String(page), per_page: '20' })
      const response = await request(`${path}?${query}`)
      return readPage(response.data, response.meta)
    },
    async register(token) {
      const response = await request(path, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ token }),
      })
      return readBot(response.data)
    },
  }
}
