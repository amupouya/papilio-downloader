import type {
  Admission, Appearance, Delivery, FormatInspection, FormatPreference, Hit, Membership, OutputFormat, Progress, Session, Source,
} from './contracts'

export class MiniAppError extends Error {
  constructor(readonly status: number) {
    super('Mini App request failed')
  }
}

function json(body: object, method = 'POST'): RequestInit {
  return { method, headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body) }
}

export function createMiniAppAPI(botId: string) {
  const base = `/api/telegram/bots/${botId}/mini-app`

  async function request(path: string, init?: RequestInit, token?: string) {
    const headers = new Headers(init?.headers)
    if (token) headers.set('Authorization', `Bearer ${token}`)
    return fetch(base + path, { ...init, headers, cache: 'no-store', signal: AbortSignal.timeout(25_000) })
  }

  async function read<T>(path: string, init?: RequestInit, token?: string, membershipResult = false): Promise<T> {
    const response = await request(path, init, token)
    if (!response.ok && !(membershipResult && response.status === 403)) throw new MiniAppError(response.status)
    const envelope = await response.json()
    if (envelope.data === undefined) throw new MiniAppError(response.ok ? 502 : response.status)
    return envelope.data
  }

  return {
    session: (init_data: string) => read<Session>('/session', json({ init_data })),
    appearance: (token: string) => read<Appearance>('/appearance', undefined, token),
    async logo(token: string) {
      const response = await request('/appearance/logo', undefined, token)
      if (!response.ok || !['image/webp', 'image/png', 'image/jpeg'].includes(response.headers.get('Content-Type') ?? '')) {
        throw new MiniAppError(response.status)
      }
      return response.blob()
    },
    search: (token: string, source: Source, query: string) => read<Hit[]>(
      '/search?' + new URLSearchParams({ source, query }), undefined, token,
    ),
    inspectFormats: (token: string, text: string) => read<FormatInspection>(
      '/formats/inspections', json({ text }), token,
    ),
    formatPreference: (token: string) => read<FormatPreference>('/formats/preference', undefined, token),
    saveFormatPreference: (token: string, output_format: OutputFormat) => read<FormatPreference>(
      '/formats/preference', json({ output_format }, 'PUT'), token,
    ),
    submit: (token: string, request_id: number, text: string, output_format: OutputFormat | null) => read<Admission>(
      '/downloads', json({ request_id, text, output_format }), token, true,
    ),
    checkMembership: (token: string) => read<Membership>('/membership/checks', { method: 'POST' }, token),
    delivery: (token: string, id: number) => read<Delivery>(`/downloads/${id}`, undefined, token),
    async cancelJob(token: string, id: number, jobId: number) {
      const response = await request(`/downloads/${id}/jobs/${jobId}`, { method: 'DELETE' }, token)
      if (!response.ok) throw new MiniAppError(response.status)
    },
    progress: (token: string, id: number, jobId: number) => read<Progress>(
      `/downloads/${id}/jobs/${jobId}/process`, undefined, token,
    ),
  }
}
