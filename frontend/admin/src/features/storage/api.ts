import { AdminHttpError, isRecord } from '../../shared/http/admin'
import type { AdminRequest, AdminTransport } from '../../shared/http/admin'
import { isDate, isId, pageQuery, readPage, readRows } from '../../shared/http/pages'
import { createProvidersGateway } from './providers'

function readFile(data: unknown) {
  if (!isRecord(data) || !isId(data.id) || !isId(data.content_id) || typeof data.original_name !== 'string'
    || typeof data.mime_type !== 'string' || !isDate(data.created_at)) throw new AdminHttpError(502)
  return { id: data.id, contentId: data.content_id, name: data.original_name, mime: data.mime_type, at: data.created_at }
}
function readDestination(data: unknown) {
  if (!isRecord(data) || !isId(data.id) || (data.backend !== 'local' && data.backend !== 's3')) throw new AdminHttpError(502)
  return { id: data.id, backend: data.backend }
}
export type StoredFile = ReturnType<typeof readFile>
export type StorageDestination = ReturnType<typeof readDestination>
export type FileFilter = { name: string; mime: string; content: string }

export function createStorageGateway(request: AdminRequest, transfer: AdminTransport<Response>) {
  return {
    providers: createProvidersGateway(request),
    async list(filter: FileFilter, page: number, signal: AbortSignal) {
      const query = pageQuery(page)
      if (filter.name) query.set('original_name', filter.name)
      if (filter.mime) query.set('mime_type', filter.mime)
      if (filter.content) query.set('content_id', filter.content)
      return readPage(await request(`/storage/files?${query}`, { signal }), readFile)
    },
    async byId(id: string, signal: AbortSignal) {
      return readFile((await request(`/storage/files/${id}`, { signal })).data)
    },
    async byIds(ids: string[], signal: AbortSignal) {
      const query = new URLSearchParams(ids.map(id => ['ids', id]))
      return readRows((await request(`/storage/files/batch?${query}`, { signal })).data, readFile)
    },
    async upload(file: File, signal: AbortSignal) {
      const mime = file.type || 'application/octet-stream'
      const query = new URLSearchParams({ original_name: file.name, mime_type: mime })
      const response = await transfer(`/storage/files?${query}`, { method: 'POST', headers: { 'Content-Type': mime }, body: file, signal })
      const result: unknown = await response.json()
      if (!isRecord(result) || result.success !== true) throw new AdminHttpError(502)
      return readFile(result.data)
    },
    download(id: number, signal: AbortSignal) {
      return transfer(`/storage/files/${id}/content`, { signal })
    },
    async destination(signal: AbortSignal) {
      try { return readDestination((await request('/storage/config', { signal })).data) }
      catch (error) {
        if (error instanceof AdminHttpError && error.status === 404) return null
        throw error
      }
    },
    async saveDestination(backend: string, signal: AbortSignal) {
      const { data } = await request('/storage/config', {
        method: 'PUT', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ backend }), signal,
      })
      return readDestination(data)
    },
  }
}
export type StorageGateway = ReturnType<typeof createStorageGateway>
