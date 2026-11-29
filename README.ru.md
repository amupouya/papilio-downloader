<p align="center">
  <img src="assets/banner.png" alt="Papilio Downloader" width="100%">
</p>

<h1 align="center">Papilio Downloader</h1>

<p align="center" lang="ru">Запустите собственный загрузчик для Telegram. Ищите медиа, выбирайте формат и следите за отправкой файлов в боте или мини-приложении.</p>

<p align="center">
  <a href="README.md" lang="en"><img src="frontend/admin/src/shared/locale/flags/gb.svg" width="24" alt=""> English</a> ·
  <a href="README.fa.md" lang="fa"><img src="frontend/admin/src/shared/locale/flags/ir-lion-and-sun.svg" width="24" alt=""> فارسی</a> ·
  <strong lang="ru"><img src="frontend/admin/src/shared/locale/flags/ru.svg" width="24" alt=""> Русский</strong> ·
  <a href="README.zh-CN.md" lang="zh-CN"><img src="frontend/admin/src/shared/locale/flags/cn.svg" width="24" alt=""> 简体中文</a>
</p>

<p align="center">
  <a href="https://github.com/amupouya/papilio-downloader/actions/workflows/check.yml"><img alt="Checks" src="https://github.com/amupouya/papilio-downloader/actions/workflows/check.yml/badge.svg?branch=main"></a>
</p>

<p align="center">
  <a href="#quick-start">Быстрый запуск</a> ·
  <a href="#capabilities">Возможности</a> ·
  <a href="#development">Разработка</a> ·
  <a href="#releases">Релизы</a>
</p>

<a name="quick-start"></a>

## Быстрый запуск

Запустите установщик указанной версии по SSH на сервере Linux amd64. Он проверит архив, применит миграции и запустит все сервисы. На чистых Ubuntu и Debian установщик может поставить Docker Engine и Compose.

```bash
(f=$(mktemp) && trap 'rm -f "$f"' EXIT && curl -fsSL https://github.com/amupouya/papilio-downloader/releases/download/v1.0.0/papilio-downloader-1.0.0-linux-amd64-install.sh -o "$f" && if [ "$(id -u)" -eq 0 ]; then bash "$f"; else sudo bash "$f"; fi)
```

<details>
<summary>Установка без запроса подтверждения</summary>

```bash
(f=$(mktemp) && trap 'rm -f "$f"' EXIT && curl -fsSL https://github.com/amupouya/papilio-downloader/releases/download/v1.0.0/papilio-downloader-1.0.0-linux-amd64-install.sh -o "$f" && if [ "$(id -u)" -eq 0 ]; then bash "$f" --yes; else sudo bash "$f" --yes; fi)
```

</details>

Панель доступна на `127.0.0.1:8080`. Каталог установки по умолчанию —
`/opt/papilio-downloader`. Создайте первого администратора из той же учётной
записи, с которой запускался установщик:

```bash
cd /opt/papilio-downloader
docker compose --env-file .env --env-file release.env exec api papilio-downloader users owner
```

Для закрытой настройки используйте SSH-туннель. Для Telegram направьте
публичный HTTPS-прокси на этот порт. Зарегистрируйте токен BotFather в разделе
ботов и после проверки укажите HTTPS-адрес в настройках вебхука. Ссылка для
запуска мини-приложения появится в настройках бота. Название, логотип, цвета и
шаблон можно задать отдельно для каждого бота.

Для автономной установки скачайте установщик, архив и соседний файл
`.sha256` со [страницы релиза](https://github.com/amupouya/papilio-downloader/releases/latest).
На сервере с Docker и Compose выполните:

```bash
sudo bash papilio-downloader-1.0.0-linux-amd64-install.sh \
  --archive papilio-downloader-1.0.0-linux-amd64.tar.gz --yes
```

Для обновления используйте новый установщик с тем же каталогом. Перед
обновлением сохраните резервные копии базы, конфигурации и файлов.

<a name="capabilities"></a>

## Возможности

| Источник | Поддерживаемые возможности |
| --- | --- |
| **YouTube** | Видео, Shorts, плейлисты, аудио и поиск. |
| **Instagram** | Фото, видео, карусели в исходном порядке, Reels, истории и подборки. |
| **X и Pinterest** | Публикации и записи Spaces, пины и поиск по Pinterest. |
| **SoundCloud, Spotify и Radio Javan** | Аудио и поддерживаемые коллекции, поиск по SoundCloud и подбор полной записи для треков Spotify. |
| **TikTok и общедоступные медиа** | Публикации, прямые ссылки на файлы, публичные страницы и поддерживаемые HLS/DASH-потоки. |
| **Telegram и мини-приложение** | Несколько ботов с независимым оформлением, выбор качества, ход загрузки, проверка подписки и статистика подтверждённой отправки. |

Загрузки обрабатываются через PostgreSQL и NATS JetStream. В статистику
попадают только подтверждённые отправки. Если результат отправки неизвестен,
система не повторяет её автоматически. Некоторые источники зависят от
авторизации или региона сервера.

<a name="development"></a>

## Разработка

См. инструкции для [бэкенда](backend/README.md#development) и
[административной панели](frontend/admin/README.md). Для сборки полного пакета
выполните из корня репозитория `bash scripts/ci/package.sh 1.0.0`.

<a name="releases"></a>

## Релизы

На [странице GitHub Releases](https://github.com/amupouya/papilio-downloader/releases)
доступны установщик, архив Linux amd64 и wheel бэкенда для CPython 3.13.
Для архива и wheel опубликованы контрольные суммы.

## Лицензия

Papilio Downloader распространяется по [GNU GPL версии 3](LICENSE).
