import { AdminHttpError, isRecord } from '../../shared/http/admin'
import type { AdminRequest } from '../../shared/http/admin'
import { isCount, isDate, isId, pageQuery, readPage, readRows } from '../../shared/http/pages'

export const jobStatuses = ['ready', 'running', 'unknown', 'stored', 'partial', 'failed', 'cancelled'] as const
export type JobStatus = typeof jobStatuses[number]

function isJobStatus(value: unknown): value is JobStatus {
  return typeof value === 'string' && jobStatuses.some(status => status === value)
}

function readJob(data: unknown) {
  if (!isRecord(data) || !isId(data.id) || !isJobStatus(data.status)) throw new AdminHttpError(502)
  return { id: data.id, status: data.status }
}

function readItem(data: unknown) {
  if (!isRecord(data) || !isCount(data.position)
    || (data.file_id !== null && data.file_id !== undefined && !isId(data.file_id))
    || (data.reason !== null && data.reason !== undefined && typeof data.reason !== 'string')) throw new AdminHttpError(502)
  return { position: data.position, fileId: data.file_id, reason: data.reason }
}

function readProgress(data: unknown) {
  if (data === null) return null
  if (!isRecord(data) || !isCount(data.position) || !isCount(data.received_bytes) || !isCount(data.uploaded_bytes)
    || (data.total_bytes !== null && !isCount(data.total_bytes)) || !isDate(data.observed_at)) throw new AdminHttpError(502)
  return { position: data.position, received: data.received_bytes, uploaded: data.uploaded_bytes, total: data.total_bytes, observedAt: data.observed_at }
}

function readDetails(data: unknown) {
  const job = readJob(data)
  if (!isRecord(data) || (data.complete_in !== null && !isCount(data.complete_in))
    || (data.failure !== null && typeof data.failure !== 'string')) throw new AdminHttpError(502)
  return { ...job, items: readRows(data.items, readItem), failure: data.failure, progress: readProgress(data.progress), completeIn: data.complete_in }
}

export type JobDetails = ReturnType<typeof readDetails>
export type JobQuery = { profileId: number; status?: JobStatus }

export function createDownloadsGateway(request: AdminRequest) {
  const path = '/downloader/jobs'
  return {
    async list(filter: JobQuery, page: number, signal: AbortSignal) {
      const query = pageQuery(page)
      query.set('profile_id', String(filter.profileId))
      if (filter.status) query.set('status', filter.status)
      return readPage(await request(`${path}?${query}`, { signal }), readJob)
    },
    async details(profileId: number, id: number, signal: AbortSignal) {
      const details = readDetails((await request(`${path}/${id}/process?profile_id=${profileId}`, { signal })).data)
      if (details.id !== id) throw new AdminHttpError(502)
      return details
    },
    async cancel(profileId: number, id: number) {
      await request(`${path}/${id}/queue?profile_id=${profileId}`, { method: 'DELETE' })
    },
  }
}

export type DownloadsGateway = ReturnType<typeof createDownloadsGateway>
