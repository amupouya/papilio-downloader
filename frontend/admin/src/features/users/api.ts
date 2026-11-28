import { AdminHttpError, isRecord } from '../../shared/http/admin'
import type { AdminRequest } from '../../shared/http/admin'
import { isCount, isDate, isId, pageQuery, readPage, readRows } from '../../shared/http/pages'

function readProfile(data: unknown) {
  if (!isRecord(data) || !isId(data.id) || !isId(data.telegram_user_id) || typeof data.first_name !== 'string'
    || (data.last_name !== null && typeof data.last_name !== 'string')
    || (data.username !== null && typeof data.username !== 'string') || !isDate(data.last_started_at)) throw new AdminHttpError(502)
  return {
    id: data.id, telegramId: data.telegram_user_id, name: [data.first_name, data.last_name].filter(Boolean).join(' '),
    username: data.username, lastStart: data.last_started_at,
  }
}

function readUsage(data: unknown) {
  if (!isRecord(data) || !isId(data.profile_id) || !isCount(data.download_count) || !isCount(data.download_bytes)) throw new AdminHttpError(502)
  return { profileId: data.profile_id, count: data.download_count, bytes: data.download_bytes }
}

function readChannelStat(data: unknown) {
  if (!isRecord(data) || typeof data.channel !== 'string' || !isCount(data.download_count) || !isCount(data.download_bytes)) throw new AdminHttpError(502)
  return { channel: data.channel, count: data.download_count, bytes: data.download_bytes }
}

export type ChannelStat = ReturnType<typeof readChannelStat>

export function createUsersGateway(request: AdminRequest) {
  return {
    async count(signal: AbortSignal) {
      return readPage(await request(`/bot-users?${pageQuery(1, 1)}`, { signal }), readProfile).total
    },
    async list(search: string, page: number, signal: AbortSignal) {
      const query = pageQuery(page)
      if (search) query.set('q', search)
      const profiles = readPage(await request(`/bot-users?${query}`, { signal }), readProfile)
      const ids = new URLSearchParams()
      for (const user of profiles.rows) ids.append('profile_ids', String(user.id))
      const usage = ids.size ? await request(`/bot-users/totals/batch?${ids}`, { signal })
        .then(({ data }) => readRows(data, readUsage)).catch(() => []) : []
      const totals = new Map(usage.map(total => [total.profileId, total]))
      return { ...profiles, rows: profiles.rows.map(profile => ({ ...profile, usage: totals.get(profile.id) })) }
    },
    async profile(id: number, signal: AbortSignal) {
      const result = readProfile((await request(`/bot-users/${id}`, { signal })).data)
      if (result.id !== id) throw new AdminHttpError(502)
      return result
    },
    async stats(signal: AbortSignal) {
      const { data } = await request('/bot-users/stats', { signal })
      return readRows(data, readChannelStat)
    },
  }
}

export type UsersGateway = ReturnType<typeof createUsersGateway>
