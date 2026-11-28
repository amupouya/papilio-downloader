import { AdminHttpError, isRecord } from '../../shared/http/admin'
import type { AdminRequest } from '../../shared/http/admin'
import { isId, pageQuery, readPage, readRows } from '../../shared/http/pages'

const path = '/storage/providers'
export type ProviderInput = { key: string; title: string; description: string | null }
export type S3Input = {
  bucket: string; endpoint_url: string | null; region_name: string | null; addressing_style: string
  aws_access_key_id: string; aws_secret_access_key: string; aws_session_token: string | null
}

function readProvider(data: unknown) {
  if (!isRecord(data) || !isId(data.id) || typeof data.key !== 'string' || typeof data.title !== 'string'
    || (data.description !== null && typeof data.description !== 'string') || typeof data.is_active !== 'boolean') throw new AdminHttpError(502)
  return { id: data.id, key: data.key, title: data.title, description: data.description, active: data.is_active }
}

function readConfig(data: unknown) {
  if (!isRecord(data) || !isId(data.provider_id) || typeof data.is_empty !== 'boolean' || !isRecord(data.config)) throw new AdminHttpError(502)
  const value = data.config
  if (typeof value.has_aws_access_key_id !== 'boolean' || typeof value.has_aws_secret_access_key !== 'boolean'
    || typeof value.has_aws_session_token !== 'boolean') throw new AdminHttpError(502)
  return {
    id: data.provider_id, empty: data.is_empty, bucket: typeof value.bucket === 'string' ? value.bucket : '',
    endpoint: typeof value.endpoint_url === 'string' ? value.endpoint_url : '', region: typeof value.region_name === 'string' ? value.region_name : '',
    style: typeof value.addressing_style === 'string' ? value.addressing_style : 'auto',
    keys: value.has_aws_access_key_id && value.has_aws_secret_access_key, token: value.has_aws_session_token,
  }
}

function json(method: 'POST' | 'PATCH' | 'PUT', data: object, signal: AbortSignal): RequestInit {
  return { method, headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(data), signal }
}
export type StorageProvider = ReturnType<typeof readProvider>

export function createProvidersGateway(request: AdminRequest) {
  return {
    async list(filter: { title: string; active: string }, page: number, signal: AbortSignal) {
      const query = pageQuery(page)
      if (filter.title) query.set('title', filter.title)
      if (filter.active !== 'all') query.set('is_active', filter.active)
      return readPage(await request(`${path}?${query}`, { signal }), readProvider)
    },
    async providersByIds(ids: string[], signal: AbortSignal) {
      const query = new URLSearchParams(ids.map(id => ['ids', id]))
      return readRows((await request(`${path}/batch?${query}`, { signal })).data, readProvider)
    },
    async providersByKeys(keys: string[], signal: AbortSignal) {
      if (keys.length === 1) {
        const query = new URLSearchParams({ key: keys[0] ?? '' })
        const { data } = await request(`${path}/key?${query}`, { signal })
        return data == null ? [] : [readProvider(data)]
      }
      const query = new URLSearchParams(keys.map(key => ['keys', key]))
      return readRows((await request(`${path}/keys/batch?${query}`, { signal })).data, readProvider)
    },
    async current(signal: AbortSignal) {
      const { data } = await request(`${path}/active`, { signal })
      return data == null ? null : readProvider(data)
    },
    async record(id: number, signal: AbortSignal) {
      return readProvider((await request(`${path}/${id}`, { signal })).data)
    },
    async configs(ids: number[], signal: AbortSignal) {
      const query = new URLSearchParams(ids.map(id => ['ids', String(id)]))
      return readRows((await request(`${path}/configs/batch?${query}`, { signal })).data, readConfig)
    },
    async config(id: number, signal: AbortSignal) {
      return readConfig((await request(`${path}/${id}/config`, { signal })).data)
    },
    async create(input: ProviderInput, signal: AbortSignal) {
      return readProvider((await request(path, json('POST', input, signal))).data)
    },
    async update(id: number, { title, description }: ProviderInput, signal: AbortSignal) {
      return readProvider((await request(`${path}/${id}`, json('PATCH', { title, description }, signal))).data)
    },
    async saveConfig(id: number, input: S3Input, signal: AbortSignal) {
      return readConfig((await request(`${path}/${id}/config`, json('PUT', input, signal))).data)
    },
    async activate(id: number, active: boolean, signal: AbortSignal) {
      await request(`${path}/${id}/activity`, json('PATCH', { is_active: active }, signal))
    },
    async remove(id: number, signal: AbortSignal) {
      await request(`${path}/${id}`, { method: 'DELETE', signal })
    },
  }
}

export type ProvidersGateway = ReturnType<typeof createProvidersGateway>
