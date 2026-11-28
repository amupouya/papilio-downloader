import type { Locale } from '../../shared/preferences'

const en = {
  open: 'Register download', close: 'Close registration form', submit: 'Queue download',
  description: 'Queue for',
  mode: 'Input type', link: 'Single link', text: 'Multiple links',
  url: 'Download link', paste: 'Paste text with links', hint: 'Links are checked individually.',
  results: 'Submission results', source: 'Link', outcome: 'Outcome', request: 'Job ID',
  accepted: 'Accepted', rejected: 'Rejected',
  summary: (accepted: string, rejected: string) => `${accepted} accepted · ${rejected} rejected`,
  position: (line: string, column: string) => `Line ${line}, column ${column}`,
  noLinks: 'No download links were found in this text.',
  forbidden: 'This account cannot register download requests.',
  missingProfile: 'The selected user no longer exists.',
  unconfirmed: 'The result could not be confirmed. Check the refreshed queue before sending again.',
  invalid: 'Check the link or text and try again.',
  reasons: {
    unsafe_destination: 'Unsafe destination.',
    invalid_url: 'The link is not valid.',
    unsupported_download_operation: 'This link is not a supported download.',
    link_text_too_large: 'The pasted text is too long. Split it into smaller submissions.',
    too_many_links: 'There are too many links in this submission. Split them into smaller groups.',
  } as Readonly<Record<string, string>>,
}

export const admissionCopy: Record<Locale, typeof en> = {
  en,
  fa: {
    open: 'ثبت دانلود', close: 'بستن فرم ثبت', submit: 'افزودن به صف',
    description: 'صف کاربر',
    mode: 'نوع ورودی', link: 'یک لینک', text: 'چند لینک',
    url: 'لینک دانلود', paste: 'متن حاوی لینک‌ها', hint: 'هر لینک جداگانه بررسی می‌شه.',
    results: 'نتیجهٔ ثبت', source: 'لینک', outcome: 'نتیجه', request: 'شناسهٔ درخواست',
    accepted: 'پذیرفته شد', rejected: 'رد شد',
    summary: (accepted: string, rejected: string) => `${accepted} پذیرفته · ${rejected} ردشده`,
    position: (line: string, column: string) => `خط ${line}، نویسهٔ ${column}`,
    noLinks: 'در این متن لینکی برای دانلود پیدا نشد.',
    forbidden: 'این حساب اجازهٔ ثبت درخواست دانلود رو نداره.',
    missingProfile: 'کاربر انتخاب‌شده دیگه وجود نداره.',
    unconfirmed: 'نتیجهٔ ثبت تأیید نشد. قبل از ارسال دوباره، صف به‌روزشده رو بررسی کن.',
    invalid: 'لینک یا متن رو بررسی کن و دوباره بفرست.',
    reasons: {
      unsafe_destination: 'مقصد لینک امن نیست.',
      invalid_url: 'لینک معتبر نیست.',
      unsupported_download_operation: 'دانلود از این لینک پشتیبانی نمی‌شه.',
      link_text_too_large: 'متن طولانیه. اون رو به چند بخش کوچک‌تر تقسیم کن.',
      too_many_links: 'تعداد لینک‌ها زیاده. اون‌ها رو در چند گروه بفرست.',
    },
  },
}
