import cn from './flags/cn.webp'
import en from './flags/gb.webp'
import fa from './flags/ir-lion-and-sun.webp'
import ru from './flags/ru.webp'

export const languages = {
  en: { label: 'English', flag: en },
  fa: { label: 'فارسی', flag: fa },
  ru: { label: 'Русский', flag: ru },
  'zh-CN': { label: '简体中文', flag: cn },
}

export type Locale = keyof typeof languages

export const localeKey = 'papilio-downloader.miniapp.locale'

export function readLocale(value: unknown): Locale | undefined {
  if (typeof value !== 'string') return
  const language = value.split('-')[0]?.toLowerCase()
  if (language === 'zh') return 'zh-CN'
  if (language === 'en' || language === 'fa' || language === 'ru') return language
}
