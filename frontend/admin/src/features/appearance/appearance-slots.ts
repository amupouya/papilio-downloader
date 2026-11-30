import type { Locale } from '../../shared/preferences'
import { buttonTitle } from './button-catalog'

const textSlots = {
  settings_summary: ['Settings summary', 'خلاصهٔ تنظیمات'],
  help_heading: ['Help heading', 'عنوان راهنما'],
  search_heading: ['Search heading', 'عنوان جست‌وجو'],
  search_menu: ['Search menu text', 'متن منوی جست‌وجو'],
  search_prompt: ['Search prompt', 'درخواست عبارت جست‌وجو'],
  search_placeholder: ['Search input placeholder', 'راهنمای ورودی جست‌وجو'],
  search_results: ['Search results heading', 'عنوان نتایج جست‌وجو'],
  search_invalid: ['Invalid search input', 'عبارت جست‌وجوی نامعتبر'],
  search_empty: ['No search results', 'جست‌وجوی بدون نتیجه'],
  search_unavailable: ['Source unavailable', 'منبع جست‌وجوی در دسترس نیست'],
  start_required: ['Start required', 'لزوم شروع بات'],
  links_invalid: ['Invalid links', 'لینک‌های نامعتبر'],
  request_empty: ['No accepted downloads', 'درخواست بدون دانلود'],
  request_heading: ['Download request heading', 'عنوان درخواست دانلود'],
  request_accepted: ['Accepted downloads', 'دانلودهای پذیرفته‌شده'],
  request_skipped: ['Rejected links', 'لینک‌های پذیرفته‌نشده'],
  request_unavailable: ['Request unavailable', 'درخواست ناموجود'],
  download_format_prompt: ['Download format prompt', 'متن انتخاب فرمت دانلود'],
  download_format_checking: ['Checking source formats', 'در حال بررسی فرمت‌های منبع'],
  download_format_undisclosed: ['No published formats', 'فرمت‌های منبع نامشخص'],
  download_format_unavailable: ['Format inspection unavailable', 'بررسی فرمت در دسترس نیست'],
  download_default_prompt: ['Default download format prompt', 'متن انتخاب فرمت پیش‌فرض'],
  download_default_saved: ['Default download format saved', 'تأیید ذخیرهٔ فرمت پیش‌فرض'],
  tracking: ['Tracking label', 'برچسب پیگیری'],
  result_unavailable: ['Result unavailable', 'نتیجهٔ ناموجود'],
  membership_required: ['Membership required', 'لزوم عضویت'],
  membership_unavailable: ['Membership lookup unavailable', 'استعلام عضویت ناموفق'],
  membership_confirmed: ['Membership confirmed', 'عضویت تأییدشده'],
  status_waiting: ['Queued status', 'وضعیت صف'],
  status_preparing: ['Preparing source', 'در حال آماده‌سازی منبع'],
  status_downloading: ['Downloading file', 'در حال دانلود فایل'],
  status_converting: ['Converting file', 'در حال تبدیل فایل'],
  status_uploading: ['Storing file', 'در حال ذخیرهٔ فایل'],
  status_transferred: ['Finalizing file', 'در حال نهایی‌کردن فایل'],
  status_download_bytes: ['Source bytes', 'حجم دریافتی از منبع'],
  status_upload_bytes: ['Storage bytes', 'حجم منتقل‌شده به ذخیره‌سازی'],
  status_eta: ['Remaining time', 'زمان باقی‌مانده'],
  status_sent_files: ['Sent files', 'تعداد فایل‌های ارسال‌شده'],
  status_sending: ['Sending status', 'وضعیت ارسال'],
  status_sent: ['Sent status', 'وضعیت ارسال‌شده'],
  status_partial: ['Partial status', 'وضعیت ارسال ناقص'],
  status_empty: ['Empty status', 'وضعیت بدون فایل'],
  status_failed: ['Failed status', 'وضعیت ناموفق'],
  status_unknown: ['Unknown status', 'وضعیت نامشخص'],
  status_progress: ['Progress counter', 'شمارندهٔ پیشرفت'],
  transfer_complete: ['Completed delivery', 'تحویل کامل فایل‌ها'],
  transfer_partial: ['Partial delivery', 'تحویل ناقص فایل‌ها'],
  transfer_failed: ['Failed delivery', 'تحویل ناموفق فایل‌ها'],
  ph_expiry_notice: ['PH file expiry notice', 'مهلت ذخیرهٔ فایل PH'],
  file_delete_unconfirmed: ['File deletion not confirmed', 'حذف تأیید نشدهٔ فایل'],
  inline_link: ['Inline result link label', 'عنوان لینک نتیجهٔ اینلاین'],
} as const

export const imageSlots = {
  help: ['Help', 'راهنما'],
  search: ['Search menu', 'منوی جست‌وجو'],
  search_youtube: ['YouTube search', 'جست‌وجوی یوتیوب'],
  search_soundcloud: ['SoundCloud search', 'جست‌وجوی ساندکلاد'],
  search_pinterest: ['Pinterest search', 'جست‌وجوی پینترست'],
  complete: ['Completed delivery', 'تحویل فایل‌ها'],
  download: ['Download receipt', 'رسید دانلود'],
  membership: ['Channel membership', 'عضویت چنل'],
} as const

const tokens = {
  settings_summary: ['{language}', '{mode}', '{video}', '{audio}'],
  search_results: ['{source}'],
  request_accepted: ['{count}'],
  request_skipped: ['{count}'],
  status_progress: ['{ready}', '{total}'],
  status_downloading: ['{position}'],
  status_converting: ['{position}'],
  status_uploading: ['{position}'],
  status_transferred: ['{position}'],
  status_download_bytes: ['{size}'],
  status_upload_bytes: ['{size}'],
  status_eta: ['{seconds}'],
  status_sent_files: ['{count}'],
  transfer_complete: ['{count}'],
  transfer_partial: ['{count}'],
  transfer_failed: ['{count}'],
  ph_expiry_notice: ['{seconds}'],
  button_search_pick: ['{number}'],
  button_promotion_join: ['{channel}'],
  button_download_format_video: ['{quality}'],
  button_download_format_mp3: ['{quality}'],
} as const

export function textOptions(locale: Locale, buttonKeys: readonly string[]) {
  const index = locale === 'fa' ? 1 : 0
  const button = locale === 'fa' ? 'دکمه' : 'Button'
  return [
    ...Object.entries(textSlots).map(([value, labels]) => ({ value, label: labels[index] })),
    ...buttonKeys.map(key => ({ value: 'button_' + key, label: button + ' · ' + buttonTitle(key, locale) })),
  ]
}

export function imageOptions(locale: Locale) {
  return Object.entries(imageSlots).map(([value, labels]) => ({ value, label: labels[locale === 'fa' ? 1 : 0] }))
}

export function variableNames(key: string) {
  return tokens[key as keyof typeof tokens] ?? []
}
