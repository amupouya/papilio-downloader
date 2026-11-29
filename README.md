<p align="center">
  <img src="assets/banner.png" alt="Papilio Downloader" width="100%">
</p>

<h1 align="center">Papilio Downloader</h1>

<p align="center" lang="en">Host your own Telegram downloader. Search supported sources, choose a format, and follow deliveries in chat or the Mini App.</p>

<p align="center">
  <strong lang="en"><img src="frontend/admin/src/shared/locale/flags/gb.svg" width="24" alt=""> English</strong> ·
  <a href="README.fa.md" lang="fa"><img src="frontend/admin/src/shared/locale/flags/ir-lion-and-sun.svg" width="24" alt=""> فارسی</a> ·
  <a href="README.ru.md" lang="ru"><img src="frontend/admin/src/shared/locale/flags/ru.svg" width="24" alt=""> Русский</a> ·
  <a href="README.zh-CN.md" lang="zh-CN"><img src="frontend/admin/src/shared/locale/flags/cn.svg" width="24" alt=""> 简体中文</a>
</p>

<p align="center">
  <a href="https://github.com/amupouya/papilio-downloader/actions/workflows/check.yml"><img alt="Checks" src="https://github.com/amupouya/papilio-downloader/actions/workflows/check.yml/badge.svg?branch=main"></a>
</p>

<p align="center">
  <a href="#quick-start">Quick start</a> ·
  <a href="#capabilities">Capabilities</a> ·
  <a href="#development">Development</a> ·
  <a href="#releases">Releases</a>
</p>

<a name="quick-start"></a>

## Quick start

On a Linux amd64 server, run the versioned installer over SSH. It verifies the release archive, applies migrations and starts the complete stack. On a fresh Ubuntu or Debian host without Docker, it can install Docker Engine and Compose.

```bash
(f=$(mktemp) && trap 'rm -f "$f"' EXIT && curl -fsSL https://github.com/amupouya/papilio-downloader/releases/download/v1.0.0/papilio-downloader-1.0.0-linux-amd64-install.sh -o "$f" && if [ "$(id -u)" -eq 0 ]; then bash "$f"; else sudo bash "$f"; fi)
```

<details>
<summary>Install without prompts</summary>

```bash
(f=$(mktemp) && trap 'rm -f "$f"' EXIT && curl -fsSL https://github.com/amupouya/papilio-downloader/releases/download/v1.0.0/papilio-downloader-1.0.0-linux-amd64-install.sh -o "$f" && if [ "$(id -u)" -eq 0 ]; then bash "$f" --yes; else sudo bash "$f" --yes; fi)
```

</details>

The panel listens on `127.0.0.1:8080`. The default install directory is
`/opt/papilio-downloader`. After installation, create the first administrator:

```bash
cd /opt/papilio-downloader # enter with the same account that ran the installer
docker compose --env-file .env --env-file release.env exec api papilio-downloader users owner
```

Open the panel over an SSH port forward for private setup, or point your HTTPS
reverse proxy at `127.0.0.1:8080`. For example, a Caddy instance running on the
host can use:

```caddyfile
downloader.example.com {
    reverse_proxy 127.0.0.1:8080
}
```

In **Telegram bots**, register your BotFather token. After the bot is verified,
set its managed webhook to your HTTPS origin. Use the launch URL shown in the
per-bot **Mini App** settings. Each bot can have its own name, logo, colors and
layout. Telegram's [cloud Bot API](https://core.telegram.org/bots/api#senddocument)
allows uploads up to 50 MB. See the [backend guide](backend/README.md#quick-start)
for the optional local Bot API and larger files.

<details>
<summary>Offline installation and upgrades</summary>

On a server with Docker and Compose already installed, download the installer,
archive and matching `.sha256` file from the [release page](https://github.com/amupouya/papilio-downloader/releases/latest),
then run:

```bash
sudo bash papilio-downloader-1.0.0-linux-amd64-install.sh \
  --archive papilio-downloader-1.0.0-linux-amd64.tar.gz --yes
```

The archive includes all runtime images. Media downloads still need network
access. Run the newer installer against the same directory to upgrade. Back
up PostgreSQL, the configuration and the file volume first. The installer
preserves them and applies forward migrations. It does not roll back database
changes. Use `--directory /absolute/path` and `--port 8080` to customize a
new installation. To view service logs, run
`docker compose --env-file .env --env-file release.env logs -f` from the
installation directory. The most recent install is recorded in `install.log`.

</details>

<a name="capabilities"></a>

## Capabilities

| Area | What Downloader supports |
| --- | --- |
| **YouTube** | Videos, Shorts, playlists, audio and search. |
| **Instagram** | Photos, videos, ordered carousels, Reels, stories and highlights. |
| **X and Pinterest** | X posts and recorded Spaces, Pinterest pins and search. |
| **SoundCloud, Spotify and Radio Javan** | Audio and supported collections, with SoundCloud search and catalogue-to-audio matching for Spotify. |
| **TikTok and public media** | TikTok posts, direct files, public pages and supported HLS/DASH streams. |
| **Telegram** | Multi-bot setup, per-bot appearance, search, quality preferences, progress, membership gates and confirmed delivery reports. |
| **Telegram Mini App** | Three dark-first mobile layouts, home-screen installation, per-bot branding, format inspection and download progress. |

Downloads run through PostgreSQL, a transactional outbox and NATS JetStream.
Only confirmed deliveries count toward totals. A delivery whose outcome is
unknown is not automatically resent. Some sources may require credentials or
restrict access by host or region.

<a name="development"></a>

## Development

Use the [backend guide](backend/README.md#development) for local checks and
wheel builds. See the [admin frontend](frontend/admin/README.md) for its
development setup. Run the Mini App locally with:

```bash
pnpm --dir frontend/miniapp install --frozen-lockfile
pnpm --dir frontend/miniapp dev
```

Both frontends accept `PAPILIO_API_ORIGIN`. Build the complete install bundle
from the repository root with `bash scripts/ci/package.sh 1.0.0`.

<a name="releases"></a>

## Releases

[GitHub Releases](https://github.com/amupouya/papilio-downloader/releases)
distributes the versioned installer, complete Linux amd64 archive with
its checksum, and CPython 3.13 backend wheel with its checksum. The
[release workflow](.github/workflows/release.yml) builds and verifies the
release from the same `main` commit that passed Checks.

## License

Papilio Downloader is licensed under the [GNU General Public License version 3](LICENSE).
Third-party software and service marks retain their own licenses and ownership.
