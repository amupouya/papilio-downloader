import { AdminHttpError, isRecord } from '../../shared/http/admin'
import type { AdminRequest } from '../../shared/http/admin'
import { isCount, isDate, isId, pageQuery, readPage, readRows } from '../../shared/http/pages'

export const jobStatuses = ['ready', 'running', 'unknown', 'stored', 'partial', 'failed', 'cancelled'] as const
export type JobStatus = typeof jobStatuses[number]
export const downloadFormats = ['original', 'audio', 'v360', 'v480', 'v720', 'v1080', 'a128', 'a192', 'a320'] as const
export type DownloadFormat = typeof downloadFormats[number]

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
export type JobQuery = { profileId: number; status?: JobStatus; ids?: string[] }

export type DownloadSubmission = { offset: number } & (
  { id: number; error: null } | { id: null; error: string }
)

function readSubmission(data: unknown): DownloadSubmission {
  if (!isRecord(data) || !isCount(data.offset)) throw new AdminHttpError(502)
  if (isId(data.download_id) && data.error === null) {
    return { offset: data.offset, id: data.download_id, error: null }
  }
  if (data.download_id === null && typeof data.error === 'string' && data.error) {
    return { offset: data.offset, id: null, error: data.error }
  }
  throw new AdminHttpError(502)
}

export function createDownloadsGateway(request: AdminRequest) {
  const path = '/downloader/jobs'
  return {
    async list(filter: JobQuery, page: number, signal: AbortSignal) {
      const id = filter.ids?.[0]
      if (id) {
        const query = new URLSearchParams({ profile_id: String(filter.profileId) })
        let rows: ReturnType<typeof readJob>[]
        if (filter.ids?.length === 1) {
          try { rows = [readJob((await request(`${path}/${id}?${query}`, { signal })).data)] }
          catch (error) {
            if (!(error instanceof AdminHttpError) || error.status !== 404) throw error
            rows = []
          }
        } else {
          for (const value of filter.ids ?? []) query.append('ids', value)
          rows = readRows((await request(`${path}/batch?${query}`, { signal })).data, readJob)
        }
        return { rows, total: rows.length, pages: 1, previous: false, next: false }
      }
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
    async submitLink(profileId: number, url: string, signal: AbortSignal, outputFormat?: DownloadFormat) {
      const { data } = await request(path, {
        method: 'POST', signal, headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ profile_id: profileId, url, output_format: outputFormat }),
      })
      if (!isRecord(data) || !isId(data.id)) throw new AdminHttpError(502)
      return data.id
    },
    async submitText(profileId: number, text: string, signal: AbortSignal, outputFormat?: DownloadFormat) {
      try {
        const { data } = await request(`${path}/text`, {
          method: 'POST', signal, headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ profile_id: profileId, text, output_format: outputFormat }),
        })
        const rows = readRows(data, readSubmission)
        if (!rows.some(row => row.id !== null)) throw new AdminHttpError(502)
        return rows
      } catch (error) {
        if (!(error instanceof AdminHttpError) || error.status !== 400
          || error.code !== 'no_accepted_download_links' || !isRecord(error.body)) throw error
        const rows = readRows(error.body.data, readSubmission)
        if (rows.some(row => row.id !== null)) throw new AdminHttpError(502)
        return rows
      }
    },
    async cancel(profileId: number, id: number) {
      await request(`${path}/${id}/queue?profile_id=${profileId}`, { method: 'DELETE' })
    },
    async forward(profileId: number, id: number, signal: AbortSignal) {
      const { data } = await request(`${path}/${id}/queue?profile_id=${profileId}`, { method: 'POST', signal })
      if (!isRecord(data) || data.id !== id) throw new AdminHttpError(502)
    },
    async progressAccess(profileId: number, id: number, signal: AbortSignal) {
      const { data } = await request(`${path}/${id}/process/access?profile_id=${profileId}`, { method: 'POST', signal })
      if (!isRecord(data) || typeof data.token !== 'string' || !isDate(data.expires_at)) throw new AdminHttpError(502)
      return { token: data.token, expires: data.expires_at }
    },
  }
}

export type DownloadsGateway = ReturnType<typeof createDownloadsGateway>
