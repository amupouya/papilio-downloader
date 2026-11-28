export type AdminResponse = { data: unknown; meta: unknown }
export type AdminTransport<T> = (path: `/${string}`, init?: RequestInit) => Promise<T>
export type AdminRequest = AdminTransport<AdminResponse>

export class AdminHttpError extends Error {
  constructor(readonly status: number, readonly code?: string, readonly body?: unknown) {
    super('Admin request failed')
  }
}

export function isRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === 'object' && value !== null && !Array.isArray(value)
}

async function sendAdmin(path: `/${string}`, init?: RequestInit, deadline: AbortSignal | null = AbortSignal.timeout(12_000)): Promise<Response> {
  const signal = deadline && init?.signal ? AbortSignal.any([deadline, init.signal]) : deadline ?? init?.signal
  const response = await fetch('/api/admin' + path, {
    cache: 'no-store',
    ...init,
    signal,
  })
  if (!response.ok) {
    const body: unknown = await response.json().catch(() => undefined)
    const envelope = isRecord(body) && body.success === false ? body : undefined
    const error = isRecord(body) ? body.error : undefined
    const code = typeof envelope?.message_code === 'string' ? envelope.message_code
      : isRecord(error) && typeof error.message_code === 'string' ? error.message_code : undefined
    throw new AdminHttpError(response.status, code, envelope)
  }
  return response
}

export const requestAdminTransfer: AdminTransport<Response> = (path, init) => sendAdmin(path, init, null)

export const requestAdmin: AdminRequest = async (path, init) => {
  const response = await sendAdmin(path, init)
  if (response.status === 204) return { data: undefined, meta: undefined }
  const body: unknown = await response.json().catch(() => undefined)
  if (!isRecord(body) || body.success !== true) throw new AdminHttpError(502)
  return { data: body.data, meta: body.meta }
}

export const requestAdminPreview: AdminTransport<Blob> = async (path, init) => {
  const response = await sendAdmin(path, init)
  const type = response.headers.get('Content-Type')?.split(';')[0]
  if (type !== 'image/png' && type !== 'image/jpeg' && type !== 'image/webp'
    && type !== 'video/webm' && type !== 'application/x-tgsticker') {
    throw new AdminHttpError(502)
  }
  return response.blob()
}
