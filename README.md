<p align="center">
  <img src="assets/banner.png" alt="Papilio Downloader with its supported media sources" width="100%">
</p>

<h1 align="center">Papilio Downloader</h1>

<p align="center">Download media through a self-hosted Telegram bot. Search supported sources, follow download progress, and receive the original files in chat.</p>

<p align="center"><strong>English</strong> · <a href="README.fa.md" lang="fa">فارسی</a></p>

<p align="center">
  <a href="https://github.com/amupouya/papilio-downloader/actions/workflows/check.yml"><img alt="Checks" src="https://github.com/amupouya/papilio-downloader/actions/workflows/check.yml/badge.svg?branch=main"></a>
</p>

<p align="center">
  <a href="#quick-start">Quick start</a> ·
  <a href="#capabilities">Capabilities</a> ·
  <a href="#development">Development</a> ·
  <a href="#releases">Releases</a>
</p>

## Quick start

Start with the [backend setup guide](backend/README.md#quick-start) to install the API and run the download workers. The Python backend owns the bot and its webhooks. Use the separate [admin frontend](frontend/admin/README.md) to sign in, register a Telegram bot and check its latest connection status. The [Telegram Mini App](frontend/miniapp) lets users search, submit links and track delivery. Set its logo, brand, colors and template for each bot in the admin panel.

## Capabilities

| Area | What Downloader supports |
| --- | --- |
| **YouTube** | Videos, Shorts, audio and search. |
| **Instagram** | Photo and video posts, ordered carousels, Reels, stories and highlights. |
| **X and Pinterest** | X posts and recorded Spaces, Pinterest pins and search. |
| **SoundCloud, Spotify and Radio Javan** | Audio and supported collections, including SoundCloud search and matching full audio for Spotify tracks. |
| **TikTok and public media** | TikTok videos, direct files, public pages and supported HLS/DASH streams. |
| **Telegram** | Configurable bots, search, download tracking, channel membership requirements and confirmed delivery reports. |
| **Telegram Mini App** | Three dark-first mobile layouts, home-screen installation, per-bot branding, format inspection and download progress. |

Downloads run in the background through PostgreSQL, a transactional outbox and NATS JetStream. Confirmed Telegram files contribute to counts and transfer totals. A delivery whose outcome is unknown is not automatically resent. Source availability and authentication depend on the provider.

## Development

Run Python development commands from `backend/`. See the [backend development guide](backend/README.md#development) for the wheel build and for running unit and integration tests.

Run the Mini App with `pnpm --dir frontend/miniapp install --frozen-lockfile` and `pnpm --dir frontend/miniapp dev`. The admin serves its appearance preview through this dev server. Both frontends accept `PAPILIO_API_ORIGIN` when the API runs on a different local port.

Use `pnpm --dir frontend/miniapp build` for production. Serve the resulting `dist/` at `/mini-app/` on the admin's HTTPS origin and forward `/api/telegram/` to the backend with the `/api` prefix removed. In the bot’s profile settings, enter the launch URL shown in the Mini App appearance tab. The installed web app links back to its bot for Telegram sign-in and shows a reconnect screen when offline.

## Releases

The [Checks workflow](.github/workflows/check.yml) runs lint, typing and unit tests. It builds a Linux amd64 wheel for CPython 3.13 with a SHA-256 checksum.

The [release workflow](.github/workflows/release.yml) publishes the checked wheel and checksum from a successful check of the selected `main` commit. Supply the matching version tag, check run ID and release notes when dispatching it.

## License

Papilio Downloader is licensed under the [GNU General Public License version 3](LICENSE). Third-party software and source service marks retain their respective licenses and ownership.
