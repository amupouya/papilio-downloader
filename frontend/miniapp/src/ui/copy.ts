export const copy = {
  en: {
    app: 'Papilio', links: 'Download', search: 'Search', searchPlaceholder: 'Artist, song or video',
    heading: 'Download from a link', find: 'Find media', link: 'Link', placeholder: 'Paste one or more links',
    linkHint: 'Your files arrive in this bot’s chat.', paste: 'Paste', choose: 'Format',
    original: 'Original', audio: 'Audio only', submit: 'Send to my chat', lookup: 'Search',
    security: 'Open this Mini App from your Telegram bot to get started.',
    starting: 'Connecting to Telegram…', start: 'Send /start to the bot, then open the Mini App again.',
    expired: 'Reopen the Mini App from the bot to continue.', unavailable: 'Couldn’t connect. Try again.',
    retry: 'Try again', nothing: 'No results found.', searchOffline: 'This search source is unavailable.',
    requestFailed: 'The request couldn’t be submitted. Check the link and try again.',
    membership: 'Join the required channels to download.', verify: 'Check membership',
    membershipUnavailable: 'Membership could not be verified. Try again.',
    downloadStatus: 'Download status', count: 'files ready', eta: 's remaining', queued: 'In queue',
    rejected: 'links couldn’t be accepted', english: 'English', persian: 'فارسی',
    status: {
      waiting: 'Preparing your download', sending: 'Sending to your chat', sent: 'Sent to your chat',
      partial: 'Some files were sent', empty: 'No files were found', failed: 'The download failed',
      unknown: 'Delivery could not be confirmed',
    },
  },
  fa: {
    app: 'پاپیلیو', links: 'دانلود', search: 'جست‌وجو', searchPlaceholder: 'نام خواننده، آهنگ یا ویدیو',
    heading: 'دانلود از لینک', find: 'جست‌وجوی محتوا', link: 'لینک', placeholder: 'یک یا چند لینک را جای‌گذاری کن',
    linkHint: 'فایل‌ها را در گفت‌وگو با همین بات دریافت می‌کنی.', paste: 'چسباندن', choose: 'فرمت',
    original: 'اصلی', audio: 'فقط صدا', submit: 'ارسال به گفت‌وگو', lookup: 'جست‌وجو',
    security: 'برای شروع، مینی‌اپ را از داخل بات تلگرام باز کن.',
    starting: 'در حال اتصال به تلگرام…', start: 'به بات /start بفرست و دوباره مینی‌اپ را باز کن.',
    expired: 'برای ادامه، مینی‌اپ را دوباره از بات باز کن.', unavailable: 'اتصال برقرار نشد. دوباره امتحان کن.',
    retry: 'تلاش دوباره', nothing: 'نتیجه‌ای پیدا نشد.', searchOffline: 'این منبع جست‌وجو در دسترس نیست.',
    requestFailed: 'درخواست ثبت نشد. لینک را بررسی کن و دوباره تلاش کن.',
    membership: 'برای دانلود در کانال‌های زیر عضو شو.', verify: 'بررسی عضویت',
    membershipUnavailable: 'عضویت تأیید نشد. دوباره تلاش کن.',
    downloadStatus: 'وضعیت دانلود', count: 'فایل آماده', eta: 'ثانیه باقی مانده', queued: 'در صف',
    rejected: 'لینک پذیرفته نشد', english: 'English', persian: 'فارسی',
    status: {
      waiting: 'در حال آماده‌سازی دانلود', sending: 'در حال ارسال به گفت‌وگو', sent: 'به گفت‌وگو ارسال شد',
      partial: 'بخشی از فایل‌ها ارسال شد', empty: 'فایلی پیدا نشد', failed: 'دانلود ناموفق بود',
      unknown: 'تحویل فایل تأیید نشد',
    },
  },
}

export type MiniAppCopy = typeof copy.en
