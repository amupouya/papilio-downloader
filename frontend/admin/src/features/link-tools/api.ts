import { AdminHttpError, isRecord } from '../../shared/http/admin'
import type { AdminRequest } from '../../shared/http/admin'
import { isCount, isId, readRows } from '../../shared/http/pages'

function readTarget(data: unknown) {
  if (!isRecord(data) || typeof data.channel !== 'string' || typeof data.operation !== 'string') throw new AdminHttpError(502)
  return {
    channel: data.channel, operation: data.operation,
    identity: typeof data.identity === 'string' ? data.identity : null,
    owner: typeof data.owner === 'string' ? data.owner : null,
    member: typeof data.member_id === 'string' ? data.member_id : null,
    variant: typeof data.short_variant === 'string' ? data.short_variant : null,
  }
}

function readMatch(data: unknown) {
  if (!isRecord(data) || !isCount(data.offset) || (data.error !== null && typeof data.error !== 'string')) throw new AdminHttpError(502)
  return { offset: data.offset, target: data.target === null ? null : readTarget(data.target), error: data.error }
}

export type LinkMatch = ReturnType<typeof readMatch>

export function createLinkToolsGateway(request: AdminRequest) {
  return {
    async inspect(url: string, signal: AbortSignal): Promise<LinkMatch[]> {
      const { data } = await request('/downloader/links/inspections', {
        method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ url }), signal,
      })
      return [{ offset: 0, target: readTarget(data), error: null }]
    },
    async scan(text: string, signal: AbortSignal) {
      const { data } = await request('/downloader/links/scans', {
        method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ text }), signal,
      })
      return readRows(data, readMatch)
    },
    async youtubeStatus(signal: AbortSignal) {
      const { data } = await request('/downloader/credentials/youtube', { signal })
      if (!isRecord(data) || typeof data.registered !== 'boolean') throw new AdminHttpError(502)
      return data.registered
    },
    async saveYoutube(source: string, signal: AbortSignal) {
      const { data } = await request('/downloader/credentials/youtube', {
        method: 'PUT', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ source }), signal,
      })
      if (!isRecord(data) || !isId(data.id)) throw new AdminHttpError(502)
      return data.id
    },
  }
}
export type LinkToolsGateway = ReturnType<typeof createLinkToolsGateway>
