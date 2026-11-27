import { AdminHttpError, isRecord } from '../../shared/http/admin'
import type { AdminRequest, AdminTransport } from '../../shared/http/admin'
import type { AppearanceContent, AppearanceGateway, ButtonCapability, ButtonSettings, EmojiChoice, EmojiPack } from './contracts'

const botPath = (id: number) => `/telegram/bots/${id}` as const
const imagesPath = (id: number) => `${botPath(id)}/content/images` as const
const buttonPath = (id: number) => `${botPath(id)}/buttons/search` as const
const packPath = (id: number, name: string) => `${botPath(id)}/emoji/sets/${encodeURIComponent(name)}` as const

function stringMap(data: unknown): data is Record<string, string> {
  return isRecord(data) && Object.values(data).every(entry => typeof entry === 'string')
}

function nullableText(data: unknown): data is string | null {
  return data === null || typeof data === 'string'
}

function nullableFlag(data: unknown): data is boolean | null {
  return data === null || typeof data === 'boolean'
}

function readContent(data: unknown): AppearanceContent {
  if (!isRecord(data) || !stringMap(data.texts) || !stringMap(data.images)) throw new AdminHttpError(502)
  return { texts: data.texts, images: data.images }
}

function readButton(data: unknown, customKey: 'custom_emoji_id' | 'icon_custom_emoji_id'): ButtonSettings {
  if (!isRecord(data)) throw new AdminHttpError(502)
  const { style, emoji } = data
  const customEmojiId = data[customKey]
  if ((style !== null && style !== 'primary' && style !== 'success' && style !== 'danger')
    || !nullableText(emoji) || !nullableText(customEmojiId)) throw new AdminHttpError(502)
  return { style, emoji, customEmojiId }
}

function readSavedButton(data: unknown, id: number): ButtonSettings {
  if (!isRecord(data) || data.key !== 'search' || data.bot_id !== id) throw new AdminHttpError(502)
  return readButton(data, 'custom_emoji_id')
}

function readCapability(data: unknown, id: number): ButtonCapability {
  if (!isRecord(data) || data.id !== id || !nullableFlag(data.connected) || !nullableFlag(data.owner_premium)) {
    throw new AdminHttpError(502)
  }
  return { connected: data.connected, premium: data.owner_premium }
}

function readChoice(data: unknown): EmojiChoice {
  if (!isRecord(data) || typeof data.id !== 'string' || !nullableText(data.emoji)
    || !nullableText(data.custom_emoji_id) || typeof data.preview_available !== 'boolean') throw new AdminHttpError(502)
  const format = data.format === 'static' || data.format === 'tgs' || data.format === 'webm' ? data.format : null
  return { id: data.id, emoji: data.emoji, customEmojiId: data.custom_emoji_id, hasPreview: data.preview_available, format }
}

function readPack(data: unknown): EmojiPack {
  if (!isRecord(data) || typeof data.name !== 'string' || typeof data.title !== 'string'
    || typeof data.kind !== 'string' || !Array.isArray(data.items)) throw new AdminHttpError(502)
  return { name: data.name, title: data.title, kind: data.kind, items: data.items.map(readChoice) }
}

async function optional<T>(read: () => Promise<T>): Promise<T | null> {
  try {
    return await read()
  } catch (error) {
    if (error instanceof AdminHttpError && error.status === 404) return null
    throw error
  }
}

function replace(body: unknown): RequestInit {
  return { method: 'PUT', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body) }
}

function imagePath(id: number, path: unknown): `/admin/${string}` {
  const prefix = `/admin${imagesPath(id)}/` as const
  if (typeof path !== 'string' || !path.startsWith(prefix) || !/^[1-9]\d{0,18}$/.test(path.slice(prefix.length))) {
    throw new AdminHttpError(502)
  }
  return path as `/admin/${string}`
}

export function createAppearanceGateway(request: AdminRequest, preview: AdminTransport<Blob>): AppearanceGateway {
  return {
    content: id => optional(async () => readContent((await request(`${botPath(id)}/content`)).data)),
    async saveContent(id, input) {
      return readContent((await request(`${botPath(id)}/content`, replace(input))).data)
    },
    async uploadImage(id, file) {
      const query = new URLSearchParams({ original_name: file.name, mime_type: file.type })
      const { data } = await request(`${imagesPath(id)}?${query}`, {
        method: 'POST', headers: { 'Content-Type': file.type }, body: file,
      })
      return imagePath(id, isRecord(data) ? data.path : undefined)
    },
    async imagePreview(id, path, signal) {
      const file = imagePath(id, path)
      return preview(`/${file.slice('/admin/'.length)}`, { signal })
    },
    button: id => optional(async () => readSavedButton((await request(buttonPath(id))).data, id)),
    async saveButton(id, input) {
      const payload = { style: input.style, emoji: input.emoji, custom_emoji_id: input.customEmojiId }
      return readSavedButton((await request(buttonPath(id), replace(payload))).data, id)
    },
    effectiveButton: id => optional(async () => readButton(
      (await request(`${buttonPath(id)}/appearance`)).data, 'icon_custom_emoji_id',
    )),
    async capability(id) {
      return readCapability((await request(botPath(id))).data, id)
    },
    async standardEmoji() {
      const { data } = await request('/telegram/emoji/standard')
      if (!isRecord(data) || !Array.isArray(data.choices)
        || !data.choices.every((choice: unknown) => typeof choice === 'string')) throw new AdminHttpError(502)
      return data.choices
    },
    async emojiPack(id, name) {
      return readPack((await request(packPath(id, name))).data)
    },
    customPreview: (id, emojiId, signal) => preview(
      `${botPath(id)}/emoji/custom/${encodeURIComponent(emojiId)}/preview`, { signal },
    ),
    emojiPreview: (id, name, item, signal) => preview(
      `${packPath(id, name)}/previews/${encodeURIComponent(item)}?motion=true`, { signal },
    ),
  }
}
