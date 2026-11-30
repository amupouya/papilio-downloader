import persianFlag from '../../shared/locale/flags/ir-lion-and-sun.svg'
import englishFlag from '../../shared/locale/flags/gb.svg'
import russianFlag from '../../shared/locale/flags/ru.svg'
import chineseFlag from '../../shared/locale/flags/cn.svg'

export type MessageFormat = 'plain' | 'markdown'
export type MessageDraft = { source: string; format: MessageFormat }

export const contentLanguages = [
  { value: 'fa', label: 'فارسی', lang: 'fa', image: persianFlag },
  { value: 'en', label: 'English', lang: 'en', image: englishFlag },
  { value: 'ru', label: 'Русский', lang: 'ru', image: russianFlag },
  { value: 'zh', label: '简体中文', lang: 'zh-CN', image: chineseFlag },
] as const
export type ContentLanguage = (typeof contentLanguages)[number]['value']

export const messageKeys = ['welcome', 'sources', 'help'] as const
export type MessageKey = (typeof messageKeys)[number]
export const messageLimits = { welcome: 3400, sources: 4000, help: 4000 } as const
export type MessageEdit = { topic: MessageKey; language: ContentLanguage; draft: MessageDraft }
export const sourceLength = (value: string) => Array.from(value).length

export function contentKey(key: string, language: ContentLanguage) {
  return language === 'fa' ? key : language + '_' + key
}

export function readMessage(texts: Readonly<Record<string, string>>, key: string): MessageDraft {
  const markdown = texts[key + '_markdown']
  const plain = texts[key]
  return markdown !== undefined ? { source: markdown, format: 'markdown' }
    : plain !== undefined ? { source: plain, format: 'plain' } : { source: '', format: 'markdown' }
}

export function writeMessage(texts: Record<string, string>, key: string, draft: MessageDraft) {
  delete texts[key]
  delete texts[key + '_markdown']
  if (draft.source) texts[draft.format === 'markdown' ? key + '_markdown' : key] = draft.source
}
