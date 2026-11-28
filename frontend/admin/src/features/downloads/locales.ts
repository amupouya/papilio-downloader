import type { Locale } from '../../shared/preferences'

const en = {
  title: 'Download requests', description: 'View the queue and stored file results for one bot user.',
  profile: 'Profile ID', profileHint: 'Use the profile ID shown in Users, not the Telegram ID.',
  select: 'View downloads', users: 'Find a user', invalidProfile: 'Enter a valid profile ID.',
  missingProfile: 'No registered user has this profile ID.',
  chooseProfile: 'Select a user to see their download requests.', filter: 'Status', all: 'All statuses',
  list: 'Request list', forProfile: 'For', id: 'Job ID', status: 'Status', actions: 'Actions',
  copyJob: 'Copy job ID', copyFile: 'Copy file ID',
  details: 'Details', detailsFor: (id: number) => `Details for job ${id}`,
  detailTitle: (id: string) => `Job ${id}`, close: 'Close details', refresh: 'Refresh', retry: 'Retry',
  received: 'Downloaded', uploaded: 'Stored', completeIn: 'Time remaining', seconds: (value: string) => value + ' s',
  observedAt: 'Last observation', file: 'File', files: 'File outcomes', failure: 'Failure code',
  noProgress: 'No transfer measurement is available.',
  noFiles: 'No file outcomes are recorded yet.',
  loading: 'Loading…', empty: 'No download requests match.',
  forbidden: 'This account does not have access to this data.', unavailable: 'Could not load this data.',
  cancel: 'Cancel before start', confirmCancel: 'Confirm cancellation', keep: 'Keep request',
  confirmNote: 'Only a request still waiting in the queue can be cancelled.',
  cancelled: 'The queued request was cancelled.',
  cannotCancel: 'The request is no longer waiting in the queue. Refresh the details.',
  unconfirmed: 'Cancellation could not be confirmed. Refresh before trying again.',
  statusLabels: {
    ready: 'Ready', running: 'Running', unknown: 'Unknown', stored: 'Stored',
    partial: 'Partial', failed: 'Failed', cancelled: 'Cancelled',
  },
}

export const downloadCopy = {
  en,
  fa: {
    title: 'درخواست‌های دانلود', description: 'صف و نتیجهٔ ذخیره‌سازی فایل‌ها برای یک کاربر بات.',
    profile: 'شناسهٔ پروفایل', profileHint: 'شناسهٔ پروفایل در بخش کاربران رو وارد کن، نه شناسهٔ تلگرام.',
    select: 'نمایش دانلودها', users: 'پیدا کردن کاربر', invalidProfile: 'شناسهٔ معتبر پروفایل رو وارد کن.',
    missingProfile: 'کاربری با این شناسهٔ پروفایل ثبت نشده.',
    chooseProfile: 'برای دیدن درخواست‌های دانلود، یک کاربر انتخاب کن.', filter: 'وضعیت', all: 'همهٔ وضعیت‌ها',
    list: 'فهرست درخواست‌ها', forProfile: 'کاربر', id: 'شناسهٔ درخواست', status: 'وضعیت', actions: 'عملیات',
    copyJob: 'کپی شناسهٔ درخواست', copyFile: 'کپی شناسهٔ فایل',
    details: 'جزئیات', detailsFor: (id: number) => `جزئیات درخواست ${new Intl.NumberFormat('fa', { useGrouping: false }).format(id)}`,
    detailTitle: (id: string) => `درخواست ${id}`, close: 'بستن جزئیات', refresh: 'بازخوانی', retry: 'تلاش دوباره',
    received: 'دریافت‌شده', uploaded: 'ذخیره‌شده', completeIn: 'زمان باقی‌مانده', seconds: (value: string) => value + ' ثانیه',
    observedAt: 'آخرین اندازه‌گیری', file: 'فایل', files: 'نتیجهٔ فایل‌ها', failure: 'کد خطا',
    noProgress: 'هنوز اندازه‌گیری انتقال در دسترس نیست.',
    noFiles: 'هنوز نتیجه‌ای برای فایل‌ها ثبت نشده.',
    loading: 'در حال دریافت…', empty: 'درخواستی با این وضعیت پیدا نشد.',
    forbidden: 'این حساب دسترسی مشاهدهٔ این داده رو نداره.', unavailable: 'دریافت این داده ممکن نشد.',
    cancel: 'لغو پیش از شروع', confirmCancel: 'تأیید لغو', keep: 'نگه‌داشتن درخواست',
    confirmNote: 'فقط درخواستی که هنوز در صف انتظار باشه قابل لغوه.',
    cancelled: 'درخواست از صف لغو شد.',
    cannotCancel: 'درخواست دیگه در صف انتظار نیست. جزئیات رو بازخوانی کن.',
    unconfirmed: 'لغو تأیید نشد. قبل از تلاش دوباره بازخوانی کن.',
    statusLabels: {
      ready: 'آماده', running: 'در حال اجرا', unknown: 'نامشخص', stored: 'ذخیره‌شده',
      partial: 'ناقص', failed: 'ناموفق', cancelled: 'لغوشده',
    },
  },
} satisfies Record<Locale, typeof en>

export type DownloadCopy = typeof en
