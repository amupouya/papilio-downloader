<p align="center">
  <img src="assets/banner.png" alt="Papilio Downloader" width="100%">
</p>

<h1 align="center">Papilio Downloader</h1>

<p align="center" lang="fa">دانلودر تلگرام را روی سرور خودت اجرا کن. از منابع پشتیبانی‌شده جست‌وجو کن، کیفیت را انتخاب کن و تحویل فایل را در بات یا مینی‌اپ دنبال کن.</p>

<p align="center">
  <a href="README.md" lang="en"><img src="frontend/admin/src/shared/locale/flags/gb.svg" width="24" alt=""> English</a> ·
  <strong lang="fa"><img src="frontend/admin/src/shared/locale/flags/ir-lion-and-sun.svg" width="24" alt=""> فارسی</strong> ·
  <a href="README.ru.md" lang="ru"><img src="frontend/admin/src/shared/locale/flags/ru.svg" width="24" alt=""> Русский</a> ·
  <a href="README.zh-CN.md" lang="zh-CN"><img src="frontend/admin/src/shared/locale/flags/cn.svg" width="24" alt=""> 简体中文</a>
</p>

<p align="center">
  <a href="https://github.com/amupouya/papilio-downloader/actions/workflows/check.yml"><img alt="Checks" src="https://github.com/amupouya/papilio-downloader/actions/workflows/check.yml/badge.svg?branch=main"></a>
</p>

<p align="center">
  <a href="#quick-start">نصب سریع</a> ·
  <a href="#capabilities">قابلیت‌ها</a> ·
  <a href="#development">توسعه</a> ·
  <a href="#releases">انتشارها</a>
</p>

<a name="quick-start"></a>

## نصب سریع

روی سرور لینوکس amd64 این فرمان را از طریق SSH اجرا کن. نصاب بسته را بررسی می‌کند، مایگریشن‌ها را اجرا می‌کند و سرویس‌ها را بالا می‌آورد. روی Ubuntu و Debian تازه، در صورت نبود Docker، خود Docker Engine و Compose را نصب می‌کند.

```bash
(f=$(mktemp) && trap 'rm -f "$f"' EXIT && curl -fsSL https://github.com/amupouya/papilio-downloader/releases/download/v1.0.0/papilio-downloader-1.0.0-linux-amd64-install.sh -o "$f" && if [ "$(id -u)" -eq 0 ]; then bash "$f"; else sudo bash "$f"; fi)
```

<details>
<summary>نصب بدون پرسش</summary>

```bash
(f=$(mktemp) && trap 'rm -f "$f"' EXIT && curl -fsSL https://github.com/amupouya/papilio-downloader/releases/download/v1.0.0/papilio-downloader-1.0.0-linux-amd64-install.sh -o "$f" && if [ "$(id -u)" -eq 0 ]; then bash "$f" --yes; else sudo bash "$f" --yes; fi)
```

</details>

پنل به‌صورت پیش‌فرض روی `127.0.0.1:8080` بالا می‌آید و محل نصب
`/opt/papilio-downloader` است. پس از نصب از همان حسابی که نصاب را اجرا کرده،
این فرمان‌ها را برای ساخت اولین مدیر بزن:

```bash
cd /opt/papilio-downloader
docker compose --env-file .env --env-file release.env exec api papilio-downloader users owner
```

برای راه‌اندازی خصوصی از تونل SSH استفاده کن. برای تلگرام یک دامنهٔ عمومی
HTTPS به پراکسی روی همین پورت وصل کن. در بخش بات‌های تلگرام توکن BotFather
را ثبت کن و پس از تأیید، نشانی پایهٔ HTTPS را در تنظیمات وب‌هوک بگذار.
نشانی اجرای مینی‌اپ در تنظیمات همان بات نمایش داده می‌شود. هر بات می‌تواند
نام، لوگو، رنگ‌بندی و قالب خودش را داشته باشد.

برای نصب آفلاین، نصاب، آرشیو و فایل `.sha256` کنار آن را از [صفحهٔ انتشار](https://github.com/amupouya/papilio-downloader/releases/latest)
بگیر. روی سروری که Docker و Compose دارد، این فرمان را بزن. همین روش برای
به‌روزرسانی بعد از پشتیبان‌گیری از دیتابیس، تنظیمات و فایل‌ها هم کاربرد دارد.

```bash
sudo bash papilio-downloader-1.0.0-linux-amd64-install.sh \
  --archive papilio-downloader-1.0.0-linux-amd64.tar.gz --yes
```

<a name="capabilities"></a>

## قابلیت‌ها

| بخش | امکانات |
| --- | --- |
| **YouTube** | ویدیو، شورت، پلی‌لیست، صدا و جست‌وجو. |
| **Instagram** | عکس، ویدیو، پست اسلایدی به‌ترتیب، ریلز، استوری و هایلایت. |
| **X و Pinterest** | پست و اسپیس ضبط‌شدهٔ X و پین‌ها و جست‌وجوی Pinterest. |
| **SoundCloud، Spotify و Radio Javan** | صوت و مجموعه‌های قابل پشتیبانی، جست‌وجوی SoundCloud و پیدا کردن فایل صوت متناظر با قطعهٔ Spotify. |
| **TikTok و رسانهٔ عمومی** | پست‌های TikTok، فایل مستقیم، صفحه‌های عمومی و پخش HLS/DASH پشتیبانی‌شده. |
| **تلگرام و مینی‌اپ** | چند بات با ظاهر مستقل، انتخاب کیفیت، گزارش پیشرفت، بررسی عضویت و آمار تحویل تأییدشده. |

دانلودها با PostgreSQL و NATS JetStream اجرا می‌شوند. فقط تحویل تأییدشده در
آمار می‌آید و فایل با نتیجهٔ نامشخص دوباره خودکار فرستاده نمی‌شود. بعضی
منابع ممکن است به اطلاعات ورود نیاز داشته باشند یا بر اساس میزبان و منطقه
محدودیت بگذارند.

<a name="development"></a>

## توسعه

برای اجرای محلی و تست‌ها، [راهنمای بک‌اند](backend/README.md#development) و
[راهنمای پنل](frontend/admin/README.md) را ببین. بستهٔ کامل از ریشهٔ
مخزن با `bash scripts/ci/package.sh 1.0.0` ساخته می‌شود.

<a name="releases"></a>

## انتشارها

[صفحهٔ انتشار](https://github.com/amupouya/papilio-downloader/releases) نصاب
نسخه‌دار، آرشیو کامل لینوکس amd64 و wheel بک‌اند CPython 3.13 را در کنار
checksum بسته‌ها ارائه می‌کند.

## مجوز

پاپیلیو دانلودر با [GNU GPL نسخهٔ ۳](LICENSE) منتشر می‌شود.
