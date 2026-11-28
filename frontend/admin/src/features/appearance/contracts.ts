export type AppearanceContent = { texts: Record<string, string>; images: Record<string, string> }
export type BotSettings = { name: string; description: string | null; mini_app_url: string | null }
export type ButtonStyle = 'primary' | 'success' | 'danger'
export type ButtonSettings = { style: ButtonStyle | null; emoji: string | null; customEmojiId: string | null }
export type ButtonCapability = { connected: boolean | null; premium: boolean | null }
export type EmojiFormat = 'static' | 'tgs' | 'webm'
export type EmojiChoice = {
  id: string; emoji: string | null; customEmojiId: string | null; hasPreview: boolean; format: EmojiFormat | null
}
export type EmojiPack = { name: string; title: string; kind: string; items: readonly EmojiChoice[] }
export type EmojiPackChange = { id: number; status: 'queued' | 'running' | 'applied' | 'rejected' | 'unconfirmed' }
export type EmojiAsset = { file: File; fallback: string }
export type NewEmojiPack = EmojiAsset & { name: string; title: string; kind: 'regular' | 'custom_emoji' }

export type AppearanceGateway = {
  settings: (id: number) => Promise<BotSettings | null>
  saveSettings: (id: number, input: BotSettings) => Promise<BotSettings>
  content: (id: number) => Promise<AppearanceContent | null>
  saveContent: (id: number, input: AppearanceContent) => Promise<AppearanceContent>
  button: (id: number) => Promise<ButtonSettings | null>
  saveButton: (id: number, input: ButtonSettings) => Promise<ButtonSettings>
  effectiveButton: (id: number) => Promise<ButtonSettings | null>
  capability: (id: number) => Promise<ButtonCapability>
  standardEmoji: () => Promise<readonly string[]>
  emojiPack: (id: number, name: string) => Promise<EmojiPack>
  createPack: (id: number, input: NewEmojiPack, signal: AbortSignal) => Promise<EmojiPackChange>
  addPackItem: (id: number, name: string, input: EmojiAsset, signal: AbortSignal) => Promise<EmojiPackChange>
  packChange: (id: number, changeId: number, signal: AbortSignal) => Promise<EmojiPackChange>
  customPreview: (id: number, emojiId: string, signal: AbortSignal) => Promise<Blob>
  emojiPreview: (id: number, name: string, item: string, signal: AbortSignal) => Promise<Blob>
}
