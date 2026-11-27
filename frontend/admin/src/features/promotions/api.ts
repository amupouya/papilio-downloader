import { AdminHttpError, isRecord } from '../../shared/http/admin'
import type { AdminRequest } from '../../shared/http/admin'
import type { PromotionChannel, PromotionGateway } from './contracts'

const path = (botId: number) => `/telegram/bots/${botId}/promotions` as const

function readChannel(data: unknown): PromotionChannel {
  if (!isRecord(data)
    || typeof data.id !== 'number' || !Number.isSafeInteger(data.id) || data.id < 1
    || typeof data.username !== 'string' || !/^[a-z][a-z0-9_]{0,31}$/i.test(data.username)
    || typeof data.title !== 'string' || typeof data.active !== 'boolean'
    || (data.banner_url !== null && typeof data.banner_url !== 'string')) throw new AdminHttpError(502)
  return { id: data.id, username: data.username, title: data.title, active: data.active, banner: data.banner_url }
}

export function createPromotionGateway(request: AdminRequest): PromotionGateway {
  return {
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
  }
}
