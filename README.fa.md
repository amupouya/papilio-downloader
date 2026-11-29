<div dir="rtl">

<p align="center"><img src="assets/banner.png" alt="Papilio Downloader و منابع دانلود" width="100%"></p>
<h1 align="center">Papilio Downloader</h1>

<p align="center">دانلودر مستقل تلگرام برای جست‌وجوی رسانه، پیگیری دانلود و دریافت فایل اصلی در چت.</p>
<p align="center"><a href="README.md" lang="en">English</a> · <strong>فارسی</strong></p>

## نصب سریع

برای نصب از سورس، به Python 3.13 و کامپایلر C نیاز دارید. PostgreSQL با افزونهٔ `permuteseq`، سرویس NATS با JetStream و Redis را جداگانه راه‌اندازی کنید. برای پردازش رسانه به FFmpeg و Deno هم نیاز دارید.

<div dir="ltr">

```bash
cd backend
python3.13 -m venv .venv
source .venv/bin/activate
python -m pip install '.[tasks]'
```

</div>

برای تنظیم برنامه، ساخت حساب ادمین، اجرای API و بالا آوردن پردازش‌های دانلود به [راهنمای بک‌اند](backend/README.md#quick-start) مراجعه کنید.

## قابلیت‌ها

- دانلود از YouTube، Instagram، X، Pinterest، SoundCloud، Spotify، TikTok و Radio Javan، همراه با لینک مستقیم و استریم‌های عمومی پشتیبانی‌شده.
- جست‌وجوی YouTube، SoundCloud و Pinterest، پیگیری دانلود و تحویل فایل در چت تلگرام.
- تنظیم ظاهر هر بات، شرط عضویت، تاریخچهٔ عضویت و آمار فایل‌هایی که تحویلشان تأیید شده است.
- API مینی‌اپ برای ورود با تلگرام، جست‌وجو، ثبت لینک و وضعیت دانلود کاربر.

دستورهای ساخت بسته و اجرای تست‌ها در [راهنمای توسعهٔ بک‌اند](backend/README.md#development) آمده‌اند.

بستهٔ بک‌اند، API و بات تلگرام را اجرا می‌کند. [فرانت پنل ادمین](frontend/admin/README.md) برای ورود مدیران، ثبت بات و مشاهدهٔ آخرین وضعیت اتصال آماده است. کاربر در [مینی‌اپ تلگرام](frontend/miniapp) جست‌وجو می‌کند، لینک می‌فرستد و وضعیت دانلود را می‌بیند. مینی‌اپ با تم پیش‌فرض تیره روی صفحهٔ اصلی گوشی نصب می‌شود و برای ورود به بات تلگرام برمی‌گردد. لوگو، نام برند، رنگ‌ها و قالب هر بات را می‌توان در پنل مدیریت تنظیم کرد.

## مجوز

کد پروژه با [GNU GPLv3](LICENSE) منتشر می‌شود. نرم‌افزارها و نشان‌های سرویس‌های ثالث مجوز و مالکیت خودشان را دارند.

</div>
