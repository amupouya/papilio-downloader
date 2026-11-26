export type AdminResponse = { data: unknown; meta: unknown }
export type AdminRequest = (path: `/${string}`, init?: RequestInit) => Promise<AdminResponse>

export class AdminHttpError extends Error {
  constructor(readonly status: number, readonly code?: string) {
    super('Admin request failed')
  }
}

export function isRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === 'object' && value !== null && !Array.isArray(value)
}

export const requestAdmin: AdminRequest = async (path, init) => {
  const response = await fetch('/api/admin' + path, {
    cache: 'no-store',
    signal: AbortSignal.timeout(12_000),
    ...init,
  })
  if (response.status === 204) return { data: undefined, meta: undefined }
  const body: unknown = await response.json().catch(() => undefined)

  if (!response.ok) {
    const error = isRecord(body) ? body.error : undefined
    const code = isRecord(error) && typeof error.message_code === 'string' ? error.message_code : undefined
    throw new AdminHttpError(response.status, code)
  }
  if (!isRecord(body) || body.success !== true) throw new AdminHttpError(502)

  return { data: body.data, meta: body.meta }
}
