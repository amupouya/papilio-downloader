import { AdminHttpError, isRecord } from '../../shared/http/admin'
import type { AdminRequest } from '../../shared/http/admin'
import { readRows } from '../../shared/http/pages'

export const searchSources = ['youtube', 'pinterest', 'soundcloud'] as const
export type SearchSource = typeof searchSources[number]

function secureUrl(value: unknown) {
  if (typeof value !== 'string') return null
  try {
    const url = new URL(value)
    return url.protocol === 'https:' && !url.username && !url.password ? url.href : null
  } catch { return null }
}

function readHit(source: SearchSource, data: unknown) {
  if (!isRecord(data) || typeof data.title !== 'string') throw new AdminHttpError(502)
  const id = source === 'youtube' ? data.video_id : data.id
  if (typeof id !== 'string') throw new AdminHttpError(502)
  return {
    id, title: data.title, artist: typeof data.artist === 'string' ? data.artist : null,
    url: source === 'youtube' ? `https://www.youtube.com/watch?v=${encodeURIComponent(id)}` : secureUrl(data.url),
    thumbnail: secureUrl(data.thumbnail_url),
  }
}

export function createCatalogGateway(request: AdminRequest) {
  async function read(source: SearchSource, query: URLSearchParams, signal: AbortSignal, continuation = false) {
    const path = `/channels/${source}/search` as const
    const suffix = continuation ? '/continuation' : ''
    const { data, meta } = await request(`${path}${suffix}?${query}`, { signal })
    if (!isRecord(meta) || (meta.next_cursor !== null && typeof meta.next_cursor !== 'string')) throw new AdminHttpError(502)
    return { rows: readRows(data, row => readHit(source, row)), cursor: meta.next_cursor }
  }
  return {
    first(source: SearchSource, query: string, signal: AbortSignal) {
      return read(source, new URLSearchParams({ query }), signal)
    },
    next(source: SearchSource, cursor: string, signal: AbortSignal) {
      return read(source, new URLSearchParams({ cursor }), signal, true)
    },
  }
}

export type CatalogGateway = ReturnType<typeof createCatalogGateway>
export type SearchHit = ReturnType<typeof readHit>
