import type { Locale } from '../../shared/preferences'

const names: Record<string, readonly [string, string]> = {
  search: ['Search', 'جست‌وجو'],
  settings: ['My settings', 'تنظیمات من'],
  settings_language: ['Bot language', 'زبان بات'],
  settings_mode: ['Default download type', 'نوع دانلود پیش‌فرض'],
  settings_video: ['Video quality', 'کیفیت ویدیو'],
  settings_audio: ['Audio format', 'فرمت صدا'],
  help: ['Help', 'راهنما'],
  mini_app: ['Mini app', 'مینی‌اپ'],
  add_to_group: ['Add to group', 'افزودن به گروه'],
  add_to_channel: ['Add to channel', 'افزودن به کانال'],
  back: ['Main menu', 'منوی اصلی'],
  search_youtube: ['YouTube', 'YouTube'],
  search_soundcloud: ['SoundCloud', 'SoundCloud'],
  search_pinterest: ['Pinterest', 'Pinterest'],
  search_pick: ['Download a result', 'دانلود نتیجه'],
  search_again: ['New search', 'جست‌وجوی تازه'],
  download_status: ['Download status', 'وضعیت درخواست'],
  download_format_default: ['Saved download format', 'فرمت پیش‌فرض'],
  download_format_original: ['Original file', 'فایل اصلی'],
  download_format_audio: ['Original audio', 'صدای اصلی'],
  download_format_video: ['Video quality', 'کیفیت ویدیو'],
  download_format_mp3: ['MP3 quality', 'کیفیت MP3'],
  download_format_inspect: ['Inspect available formats', 'بررسی فرمت‌های موجود'],
  file_saved: ['File saved', 'ذخیره کردم'],
  promotion_join: ['Join channel', 'عضویت در چنل'],
  membership_recheck: ['Recheck membership', 'بررسی دوبارهٔ عضویت'],
}

export function buttonTitle(key: string, locale: Locale) {
  return names[key]?.[locale === 'fa' ? 1 : 0] ?? key
}

export const buttonCatalogCopy = {
  en: { title: 'Buttons', section: 'Button group', button: 'Button to edit', menu: 'Main menu', search: 'Search', downloads: 'Downloads', membership: 'Membership', discard: 'Discard button draft' },
  fa: { title: 'دکمه‌ها', section: 'گروه دکمه', button: 'دکمهٔ قابل ویرایش', menu: 'منوی اصلی', search: 'جست‌وجو', downloads: 'دانلود', membership: 'عضویت', discard: 'دور انداختن تغییر دکمه' },
} as const
