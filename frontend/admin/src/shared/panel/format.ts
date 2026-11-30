import type { Locale } from '../preferences'

const units = {
  en: ['B', 'KiB', 'MiB', 'GiB', 'TiB', 'PiB'],
  fa: ['بایت', 'کیبی‌بایت', 'مبی‌بایت', 'گیبی‌بایت', 'تبی‌بایت', 'پبی‌بایت'],
}

export function formatBytes(bytes: number, locale: Locale) {
  let scale = 0
  let value = bytes
  while (value >= 1024 && scale < units[locale].length - 1) {
    value /= 1024
    scale++
  }
  return new Intl.NumberFormat(locale, { maximumFractionDigits: scale ? 1 : 0 }).format(value) + ' ' + units[locale][scale]
}

const channelNames: Readonly<Record<string, string>> = {
  youtube: 'YouTube', instagram: 'Instagram', x: 'X', pinterest: 'Pinterest',
  soundcloud: 'SoundCloud', spotify: 'Spotify', tiktok: 'TikTok', threads: 'Threads', radiojavan: 'Radio Javan', ph: 'PH',
}

export function channelName(channel: string, locale: Locale) {
  if (channel === 'direct') return locale === 'fa' ? 'لینک مستقیم' : 'Direct link'
  if (channel === 'public-page') return locale === 'fa' ? 'صفحهٔ عمومی' : 'Public page'
  return channelNames[channel] ?? channel
}
