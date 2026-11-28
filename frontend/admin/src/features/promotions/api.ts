import { AdminHttpError, isRecord } from '../../shared/http/admin'
import type { AdminRequest } from '../../shared/http/admin'
import { isCount, isDate, isId, pageQuery, readPage } from '../../shared/http/pages'
import type { PromotionChannel, PromotionGateway } from './contracts'

const path = (botId: number) => `/telegram/bots/${botId}/promotions` as const

function readChannel(data: unknown): PromotionChannel {
  if (!isRecord(data)
    || typeof data.id !== 'number' || !Number.isSafeInteger(data.id) || data.id < 1
    || typeof data.username !== 'string' || !/^[a-z][a-z0-9_]{0,31}$/i.test(data.username)
    || typeof data.title !== 'string' || typeof data.active !== 'boolean'
    || (data.banner_url !== null && typeof data.banner_url !== 'string')) throw new AdminHttpError(502)
  const chatId = typeof data.chat_id === 'number' && Number.isSafeInteger(data.chat_id) ? data.chat_id : null
  return { id: data.id, username: data.username, title: data.title, active: data.active, banner: data.banner_url, chatId }
}

function readMembership(data: unknown) {
  if (!isRecord(data) || !isId(data.telegram_user_id) || !isDate(data.observed_at) || typeof data.is_member !== 'boolean') throw new AdminHttpError(502)
  return { userId: data.telegram_user_id, member: data.is_member, at: data.observed_at }
}

function readEvent(data: unknown) {
  if (!isRecord(data) || !isId(data.id) || !isCount(data.update_id)) throw new AdminHttpError(502)
  return { ...readMembership(data), id: data.id, updateId: data.update_id }
}

export function createPromotionGateway(request: AdminRequest): PromotionGateway {
  return {
    async get(botId, id, signal) {
      const { data } = await request(`${path(botId)}/${id}`, { signal })
      const channel = readChannel(data)
      if (channel.id !== id) throw new AdminHttpError(502)
      return channel
    },
    async list(botId, page) {
      const query = new URLSearchParams({ page: String(page), per_page: '20' })
      const { data, meta } = await request(`${path(botId)}?${query}`)
      if (!Array.isArray(data) || !isRecord(meta) || typeof meta.total_pages !== 'number'
        || !Number.isSafeInteger(meta.total_pages) || meta.total_pages < 0
        || typeof meta.has_prev !== 'boolean' || typeof meta.has_next !== 'boolean') throw new AdminHttpError(502)
      return { channels: data.map(readChannel), pages: meta.total_pages, hasPrevious: meta.has_prev, hasNext: meta.has_next }
    },
    async register(botId, username) {
      const { data } = await request(path(botId), {
        method: 'PUT', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ username }),
      })
      return readChannel(data)
    },
    async change(botId, id, input) {
      const { data } = await request(`${path(botId)}/${id}`, {
        method: 'PATCH', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(input),
      })
      const channel = readChannel(data)
      if (channel.id !== id || ('active' in input ? channel.active !== input.active : channel.banner !== input.banner_url)) {
        throw new AdminHttpError(502)
      }
      return channel
    },
    async memberships(botId, id, userId, page, signal) {
      const query = pageQuery(page)
      if (userId) query.set('telegram_user_id', userId)
      return readPage(await request(`${path(botId)}/${id}/memberships?${query}`, { signal }), readEvent)
    },
    async membership(botId, id, userId, signal) {
      const { data } = await request(`${path(botId)}/${id}/memberships/${encodeURIComponent(userId)}`, { signal })
      return readMembership(data)
    },
  }
}
