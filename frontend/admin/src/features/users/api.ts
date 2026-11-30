import { AdminHttpError, isRecord } from '../../shared/http/admin'
import type { AdminRequest } from '../../shared/http/admin'
import { isCount, isDate, isId, pageQuery, readPage, readRows } from '../../shared/http/pages'

function readProfile(data: unknown) {
  if (!isRecord(data) || !isId(data.id) || !isId(data.telegram_user_id) || typeof data.first_name !== 'string'
    || (data.last_name !== null && typeof data.last_name !== 'string')
    || (data.username !== null && typeof data.username !== 'string')
    || (data.last_started_at !== null && !isDate(data.last_started_at))) throw new AdminHttpError(502)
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
export type ProfileQuery = { search: string; ids?: string[] }

export function createUsersGateway(request: AdminRequest) {
  async function withUsage(profiles: readonly ReturnType<typeof readProfile>[], signal: AbortSignal) {
    const query = new URLSearchParams(profiles.map(row => ['profile_ids', String(row.id)]))
    const usage = query.size ? await request(`/bot-users/totals/batch?${query}`, { signal })
      .then(({ data }) => readRows(data, readUsage)).catch(() => []) : []
    const totals = new Map(usage.map(total => [total.profileId, total]))
    return profiles.map(profile => ({ ...profile, usage: totals.get(profile.id) }))
  }
  return {
    async count(signal: AbortSignal) {
      return readPage(await request(`/bot-users?${pageQuery(1, 1)}`, { signal }), readProfile).total
    },
    async list(filter: ProfileQuery, page: number, signal: AbortSignal) {
      if (filter.ids?.length) {
        const query = new URLSearchParams(filter.ids.map(id => ['ids', id]))
        const profiles = readRows((await request(`/bot-users/batch?${query}`, { signal })).data, readProfile)
        const rows = await withUsage(profiles, signal)
        return { rows, total: rows.length, pages: 1, previous: false, next: false }
      }
      const query = pageQuery(page)
      if (filter.search) query.set('q', filter.search)
      const profiles = readPage(await request(`/bot-users?${query}`, { signal }), readProfile)
      return { ...profiles, rows: await withUsage(profiles.rows, signal) }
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
    async profileTotals(id: number, signal: AbortSignal) {
      const total = readUsage((await request(`/bot-users/${id}/totals`, { signal })).data)
      if (total.profileId !== id) throw new AdminHttpError(502)
      return total
    },
    async profileStats(id: number, signal: AbortSignal) {
      const { data } = await request(`/bot-users/${id}/stats`, { signal })
      return readRows(data, readChannelStat)
    },
  }
}

export type UsersGateway = ReturnType<typeof createUsersGateway>
