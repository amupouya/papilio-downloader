export const statsCopy = {
  en: {
    title: 'Download statistics', description: 'Completed download jobs and stored files, grouped by time and source.',
    range: 'Time range', channel: 'Source', all: 'All sources', unknown: 'Unresolved source',
    '24h': 'Last 24 hours', '7d': 'Last 7 days', '30d': 'Last 30 days',
    jobs: 'Recorded results', stored: 'Stored', partial: 'Partial', failed: 'Failed', files: 'Stored files',
    bytes: 'Stored volume', results: 'Results over time', volume: 'Volume over time', sources: 'By source',
    metric: 'Chart metric', countMode: 'Results', volumeMode: 'Volume', selected: 'Selected time',
    dataTable: 'View data table', noSources: 'No sources were recorded in this range.', noBucket: 'No results recorded at this time.',
    empty: 'No completed jobs were recorded in this range.', loading: 'Loading statistics…',
    forbidden: 'You do not have access to download statistics.', unavailable: 'Statistics could not be loaded.', retry: 'Retry',
  },
  fa: {
    title: 'آمار دانلود', description: 'نتیجهٔ پردازش و فایل‌های ذخیره‌شده، به تفکیک زمان و منبع.',
    range: 'بازهٔ زمانی', channel: 'منبع', all: 'همهٔ منابع', unknown: 'منبع شناسایی‌نشده',
    '24h': '۲۴ ساعت گذشته', '7d': '۷ روز گذشته', '30d': '۳۰ روز گذشته',
    jobs: 'نتیجه‌های ثبت‌شده', stored: 'ذخیره‌شده', partial: 'ناقص', failed: 'ناموفق', files: 'فایل‌های ذخیره‌شده',
    bytes: 'حجم ذخیره‌شده', results: 'روند نتیجهٔ دانلودها', volume: 'روند حجم ذخیره‌شده', sources: 'به تفکیک منبع',
    metric: 'دادهٔ نمودار', countMode: 'تعداد', volumeMode: 'حجم', selected: 'زمان انتخاب‌شده',
    dataTable: 'مشاهدهٔ جدول داده‌ها', noSources: 'در این بازه منبعی ثبت نشده.', noBucket: 'در این زمان نتیجه‌ای ثبت نشده.',
    empty: 'در این بازه نتیجه‌ای برای دانلود ثبت نشده است.', loading: 'در حال دریافت آمار…',
    forbidden: 'به آمار دانلود دسترسی نداری.', unavailable: 'دریافت آمار ممکن نشد.', retry: 'تلاش دوباره',
  },
} as const
