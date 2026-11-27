import { AdminHttpError, isRecord } from '../../shared/http/admin'
import type { AdminRequest, AdminTransport } from '../../shared/http/admin'

export type BotImageGateway = {
  uploadImage: (botId: number, file: File) => Promise<string>
  imagePreview: (botId: number, path: string, signal: AbortSignal) => Promise<Blob>
}

const imagesPath = (botId: number) => `/telegram/bots/${botId}/content/images` as const

function imagePath(botId: number, path: unknown): `/admin/${string}` {
  const prefix = `/admin${imagesPath(botId)}/` as const
  if (typeof path !== 'string' || !path.startsWith(prefix) || !/^[1-9]\d{0,18}$/.test(path.slice(prefix.length))) {
    throw new AdminHttpError(502)
  }
  return path as `/admin/${string}`
}

export function createBotImageGateway(request: AdminRequest, preview: AdminTransport<Blob>): BotImageGateway {
  return {
    async uploadImage(botId, file) {
      const query = new URLSearchParams({ original_name: file.name, mime_type: file.type })
      const { data } = await request(`${imagesPath(botId)}?${query}`, {
        method: 'POST', headers: { 'Content-Type': file.type }, body: file,
      })
      return imagePath(botId, isRecord(data) ? data.path : undefined)
    },
    async imagePreview(botId, path, signal) {
      const file = imagePath(botId, path)
      return preview(`/${file.slice('/admin/'.length)}`, { signal })
    },
  }
}
