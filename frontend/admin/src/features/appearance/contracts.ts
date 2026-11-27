export type AppearanceContent = { texts: Record<string, string>; images: Record<string, string> }
export type ButtonStyle = 'primary' | 'success' | 'danger'
export type ButtonSettings = { style: ButtonStyle | null; emoji: string | null; customEmojiId: string | null }
export type ButtonCapability = { connected: boolean | null; premium: boolean | null }
export type EmojiFormat = 'static' | 'tgs' | 'webm'
export type EmojiChoice = {
  id: string; emoji: string | null; customEmojiId: string | null; hasPreview: boolean; format: EmojiFormat | null
}
export type EmojiPack = { name: string; title: string; kind: string; items: readonly EmojiChoice[] }

export type AppearanceGateway = {
  content: (id: number) => Promise<AppearanceContent | null>
  saveContent: (id: number, input: AppearanceContent) => Promise<AppearanceContent>
  uploadImage: (id: number, file: File) => Promise<string>
  imagePreview: (id: number, path: string, signal: AbortSignal) => Promise<Blob>
  button: (id: number) => Promise<ButtonSettings | null>
  saveButton: (id: number, input: ButtonSettings) => Promise<ButtonSettings>
  effectiveButton: (id: number) => Promise<ButtonSettings | null>
  capability: (id: number) => Promise<ButtonCapability>
  standardEmoji: () => Promise<readonly string[]>
  emojiPack: (id: number, name: string) => Promise<EmojiPack>
  customPreview: (id: number, emojiId: string, signal: AbortSignal) => Promise<Blob>
  emojiPreview: (id: number, name: string, item: string, signal: AbortSignal) => Promise<Blob>
}
