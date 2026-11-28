import { AdminHttpError, isRecord } from '../../shared/http/admin'
import type { AdminRequest } from '../../shared/http/admin'
import type { Bot, BotGateway, BotPage, Registration } from './contracts'

const path = '/telegram/bots'
const botAPIPath = '/telegram/bot-api'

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

function readRegistration(data: unknown): Registration {
  if (!isRecord(data) || !isCount(data.id) || data.id === 0) throw new AdminHttpError(502)
  const id = data.id
  if (data.status === 'queued' && data.bot_id === null && data.error_code === null) return { id, status: 'queued' }
  if (data.status === 'confirmed' && isCount(data.bot_id) && data.bot_id > 0 && data.error_code === null) {
    return { id, status: 'confirmed', botId: data.bot_id }
  }
  if (data.status === 'failed' && data.bot_id === null) {
    if (data.error_code === 'telegram_bot_rejected') return { id, status: 'failed', issue: 'rejected' }
    if (data.error_code === 'telegram_bot_unconfirmed') return { id, status: 'failed', issue: 'telegramUnavailable' }
  }
  throw new AdminHttpError(502)
}

export function createBotGateway(request: AdminRequest): BotGateway {
  return {
    async readBotAPI() {
      const { data } = await request(botAPIPath)
      if (isRecord(data) && data.api_id === null) return null
      return readAPIId(data)
    },
    async saveBotAPI(apiId, apiHash) {
      const { data } = await request(botAPIPath, {
        method: 'PUT',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ api_id: apiId, api_hash: apiHash }),
      })
      return readAPIId(data)
    },
    async list(page) {
      const query = new URLSearchParams({ page: String(page), per_page: '20' })
      const response = await request(`${path}?${query}`)
      return readPage(response.data, response.meta)
    },
    async get(id) {
      const response = await request(`${path}/${id}`)
      return readBot(response.data)
    },
    async registration(id) {
      const response = await request(`${path}/registrations/${id}`)
      const attempt = readRegistration(response.data)
      if (attempt.id !== id) throw new AdminHttpError(502)
      return attempt
    },
    async register(token, ownerTelegramId) {
      const response = await request(path, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ token, owner_telegram_id: ownerTelegramId }),
      })
      const attempt = readRegistration(response.data)
      if (attempt.status !== 'queued') throw new AdminHttpError(502)
      return attempt
    },
  }
}

function readAPIId(data: unknown): number {
  if (!isRecord(data) || !isCount(data.api_id) || data.api_id === 0) throw new AdminHttpError(502)
  return data.api_id
}
