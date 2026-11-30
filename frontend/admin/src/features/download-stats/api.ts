import { AdminHttpError, isRecord } from '../../shared/http/admin'
import type { AdminRequest } from '../../shared/http/admin'
import { isCount, isDate, readRows } from '../../shared/http/pages'

export const channels = [
  'direct', 'public-page', 'youtube', 'instagram', 'x', 'pinterest',
  'soundcloud', 'spotify', 'tiktok', 'threads', 'radiojavan', 'ph',
] as const

export const periods = {
  '24h': { hours: 24, bucket: 'hour' },
  '7d': { hours: 168, bucket: 'day' },
  '30d': { hours: 720, bucket: 'day' },
} as const
export type Period = keyof typeof periods
export type SourceRange = { from: Date; to: Date; channel: string }
export type StatsRange = SourceRange & { period: Period }

export function statsRange(period: Period, channel: string, to = new Date()): StatsRange {
  const { hours } = periods[period]
  return { from: new Date(to.getTime() - hours * 3_600_000), to, period, channel }
}

function readCounters(data: unknown) {
  if (!isRecord(data) || !isCount(data.stored_jobs) || !isCount(data.partial_jobs)
    || !isCount(data.failed_jobs) || !isCount(data.stored_files) || !isCount(data.stored_bytes)) throw new AdminHttpError(502)
  return { stored: data.stored_jobs, partial: data.partial_jobs, failed: data.failed_jobs, files: data.stored_files, bytes: data.stored_bytes }
}

function readPoint(data: unknown) {
  if (!isRecord(data) || !isDate(data.bucket_at)
    || (data.channel !== null && typeof data.channel !== 'string')) throw new AdminHttpError(502)
  return { ...readCounters(data), at: data.bucket_at, channel: data.channel }
}

function readTotals(data: unknown) {
  if (!isRecord(data) || !isCount(data.jobs)) throw new AdminHttpError(502)
  return { ...readCounters(data), jobs: data.jobs }
}

function readSource(data: unknown) {
  if (!isRecord(data) || (data.channel !== null && typeof data.channel !== 'string')) throw new AdminHttpError(502)
  return { channel: data.channel, ...readTotals(data.totals) }
}

export type StatsPoint = ReturnType<typeof readPoint>
export type SourceStats = ReturnType<typeof readSource>

function windowQuery(range: SourceRange) {
  const query = new URLSearchParams({ from_at: range.from.toISOString(), to_at: range.to.toISOString() })
  if (range.channel !== 'all') query.set('channel', range.channel)
  return query
}

export function createDownloadStatsGateway(request: AdminRequest) {
  return {
    async read(range: StatsRange, signal: AbortSignal) {
      const query = windowQuery(range)
      query.set('bucket', periods[range.period].bucket)
      const { data, meta } = await request(`/downloader/stats/series?${query}`, { signal })
      if (!isRecord(meta)) throw new AdminHttpError(502)
      return { points: readRows(data, readPoint), totals: readTotals(meta.totals) }
    },
    async readSources(range: SourceRange, signal: AbortSignal) {
      const { data } = await request(`/downloader/stats/sources?${windowQuery(range)}`, { signal })
      return readRows(data, readSource)
    },
  }
}

export type DownloadStatsGateway = ReturnType<typeof createDownloadStatsGateway>
export type DownloadStats = Awaited<ReturnType<DownloadStatsGateway['read']>>
