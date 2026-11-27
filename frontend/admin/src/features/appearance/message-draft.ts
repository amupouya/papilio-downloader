export type MessageKey = 'welcome' | 'help'
export type MessageFormat = 'plain' | 'markdown'
export type MessageDraft = { source: string; format: MessageFormat }

export const messageKeys = ['welcome', 'help'] as const
export const messageLimits = { welcome: 3400, help: 4000 } as const
export const sourceLength = (value: string) => Array.from(value).length

export function readMessage(texts: Record<string, string>, key: MessageKey): MessageDraft {
  const markdown = texts[key + '_markdown']
  const plain = texts[key]
  return markdown !== undefined ? { source: markdown, format: 'markdown' }
    : plain !== undefined ? { source: plain, format: 'plain' } : { source: '', format: 'markdown' }
}

export function writeMessage(texts: Record<string, string>, key: MessageKey, draft: MessageDraft) {
  delete texts[key]
  delete texts[key + '_markdown']
  if (draft.source) texts[draft.format === 'markdown' ? key + '_markdown' : key] = draft.source
}
