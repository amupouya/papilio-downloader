import { AdminHttpError, isRecord } from '../../shared/http/admin'
import type { AdminRequest, AdminTransport } from '../../shared/http/admin'
import { isId, readRows } from '../../shared/http/pages'
import { createMiniAppAppearanceGateway } from '../miniapp-appearance/api'
import type { AppearanceContent, AppearanceGateway, ButtonCapability, ButtonSettings, ButtonSpec, ButtonStyle, EmojiAsset, EmojiChoice, EmojiPack, EmojiPackChange } from './contracts'

const botPath = (id: number) => `/telegram/bots/${id}` as const
const buttonPath = (id: number, key: string) => `${botPath(id)}/buttons/${encodeURIComponent(key)}` as const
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

function nullableStyle(value: unknown): value is ButtonStyle | null {
  return value === null || value === 'primary' || value === 'success' || value === 'danger'
}

function readContent(data: unknown): AppearanceContent {
  if (!isRecord(data) || !stringMap(data.texts) || !stringMap(data.images)) throw new AdminHttpError(502)
  return { texts: data.texts, images: data.images }
}

function readButton(data: unknown, customKey: 'custom_emoji_id' | 'icon_custom_emoji_id'): ButtonSettings {
  if (!isRecord(data)) throw new AdminHttpError(502)
  const { style, emoji } = data
  const customEmojiId = data[customKey]
  if (!nullableStyle(style) || !nullableText(emoji) || !nullableText(customEmojiId)) throw new AdminHttpError(502)
  return { style, emoji, customEmojiId }
}

function readSavedButton(data: unknown, id: number, key: string): ButtonSettings {
  if (!isRecord(data) || data.key !== key || data.bot_id !== id) throw new AdminHttpError(502)
  return readButton(data, 'custom_emoji_id')
}

function readButtonSpec(data: unknown): ButtonSpec {
  if (!isRecord(data) || typeof data.key !== 'string' || !/^[a-z][a-z0-9_]*$/.test(data.key)
    || typeof data.default_emoji !== 'string' || !nullableStyle(data.default_style)
    || (data.group !== 'menu' && data.group !== 'search' && data.group !== 'downloads' && data.group !== 'membership')) {
    throw new AdminHttpError(502)
  }
  return { key: data.key, group: data.group, defaultEmoji: data.default_emoji, defaultStyle: data.default_style }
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

function readSettings(data: unknown) {
  if (!isRecord(data) || typeof data.name !== 'string'
    || (data.description !== null && typeof data.description !== 'string')
    || (data.mini_app_url !== null && typeof data.mini_app_url !== 'string')
    || (data.delete_after_save !== undefined && typeof data.delete_after_save !== 'boolean')) throw new AdminHttpError(502)
  const seconds = data.ph_delete_after_seconds ?? null
  if (seconds !== null && (typeof seconds !== 'number' || !Number.isInteger(seconds)
    || seconds < 1 || seconds > 86_400)) throw new AdminHttpError(502)
  return {
    name: data.name, description: data.description, mini_app_url: data.mini_app_url,
    delete_after_save: data.delete_after_save ?? false, ph_delete_after_seconds: seconds,
  }
}

function readPackChange(data: unknown): EmojiPackChange {
  if (!isRecord(data) || !isId(data.id)) throw new AdminHttpError(502)
  const status = data.status
  if (status !== 'queued' && status !== 'running' && status !== 'applied' && status !== 'rejected' && status !== 'unconfirmed') throw new AdminHttpError(502)
  return { id: data.id, status }
}

function assetForm(input: EmojiAsset) {
  const body = new FormData()
  body.set('file', input.file)
  body.set('fallback', input.fallback)
  return body
}

export function createAppearanceGateway(request: AdminRequest, preview: AdminTransport<Blob>): AppearanceGateway {
  return {
    ...createMiniAppAppearanceGateway(request),
    settings: id => optional(async () => readSettings((await request(`${botPath(id)}/settings`)).data)),
    async saveSettings(id, input) {
      return readSettings((await request(`${botPath(id)}/settings`, replace(input))).data)
    },
    content: id => optional(async () => readContent((await request(`${botPath(id)}/content`)).data)),
    async saveContent(id, input) {
      return readContent((await request(`${botPath(id)}/content`, replace(input))).data)
    },
    async buttons(id, signal) {
      const { data } = await request(`${botPath(id)}/buttons`, { signal })
      return readRows(data, readButtonSpec)
    },
    button: (id, key) => optional(async () => readSavedButton((await request(buttonPath(id, key))).data, id, key)),
    async saveButton(id, key, input) {
      const payload = { style: input.style, emoji: input.emoji, custom_emoji_id: input.customEmojiId }
      return readSavedButton((await request(buttonPath(id, key), replace(payload))).data, id, key)
    },
    effectiveButton: (id, key) => optional(async () => readButton(
      (await request(`${buttonPath(id, key)}/appearance`)).data, 'icon_custom_emoji_id',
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
    async createPack(id, input, signal) {
      const body = assetForm(input)
      body.set('name', input.name)
      body.set('title', input.title)
      body.set('kind', input.kind)
      const { data } = await request(`${botPath(id)}/emoji/sets`, { method: 'POST', body, signal })
      return readPackChange(data)
    },
    async addPackItem(id, name, input, signal) {
      const { data } = await request(`${packPath(id, name)}/items`, { method: 'POST', body: assetForm(input), signal })
      return readPackChange(data)
    },
    async packChange(id, changeId, signal) {
      const { data } = await request(`${botPath(id)}/emoji/changes/${changeId}`, { signal })
      const record = readPackChange(data)
      if (record.id !== changeId) throw new AdminHttpError(502)
      return record
    },
    customPreview: (id, emojiId, signal) => preview(
      `${botPath(id)}/emoji/custom/${encodeURIComponent(emojiId)}/preview`, { signal },
    ),
    emojiPreview: (id, name, item, signal) => preview(
      `${packPath(id, name)}/previews/${encodeURIComponent(item)}?motion=true`, { signal },
    ),
  }
}
