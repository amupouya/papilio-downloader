<p align="center">
  <img src="assets/banner.png" alt="Papilio Downloader with its supported media sources" width="100%">
</p>

<h1 align="center">Papilio Downloader</h1>

<p align="center">Download media through a self-hosted Telegram bot. Search supported sources, follow download progress, and receive the original files in chat.</p>

<p align="center"><strong>English</strong> · <a href="README.fa.md" lang="fa">فارسی</a></p>

<p align="center">
  <a href="https://github.com/stupidprogrammer4/papilio-downloader/actions/workflows/check.yml"><img alt="Checks" src="https://github.com/stupidprogrammer4/papilio-downloader/actions/workflows/check.yml/badge.svg?branch=main"></a>
</p>

<p align="center">
  <a href="#quick-start">Quick start</a> ·
  <a href="#capabilities">Capabilities</a> ·
  <a href="#development">Development</a> ·
  <a href="#releases">Releases</a>
</p>

## Quick start

On Linux amd64, download the installer for a published version from [Releases](https://github.com/stupidprogrammer4/papilio-downloader/releases). The installer verifies the archive, prepares Docker Compose and starts the application. On Debian and Ubuntu it can install Docker when needed.

```bash
version=0.1.0
(f=$(mktemp) && trap 'rm -f "$f"' EXIT && curl -fsSL "https://github.com/stupidprogrammer4/papilio-downloader/releases/download/v$version/papilio-downloader-$version-linux-amd64-install.sh" -o "$f" && sudo bash "$f")
```

<details>
<summary>Unattended and offline install</summary>

Pass `--yes` to install without an interactive prompt. With Docker and Compose already available, use the full archive and its adjacent SHA-256 file for an offline installation.

```bash
sudo bash papilio-downloader-0.1.0-linux-amd64-install.sh --yes \
  --archive ./papilio-downloader-0.1.0-linux-amd64.tar.gz
```

Use `--directory` to select an installation directory and `--port` to set the loopback HTTP port.

For the smaller registry-based download, pass `--compose-archive ./papilio-downloader-0.1.0-linux-amd64-compose.tar.gz` instead. Keep its SHA-256 file alongside it. This mode pulls the release images from their registries.

</details>

The default installation directory is `/opt/papilio-downloader`. The HTTP API listens at `127.0.0.1:8080`. PostgreSQL, NATS JetStream and Redis run on the Compose network. The installer initializes local storage and preserves the configuration and data on updates.

Create the first administrator after installation.

```bash
cd /opt/papilio-downloader
sudo docker compose --env-file .env --env-file release.env exec api \
  papilio-downloader users owner
curl -fsS http://127.0.0.1:8080/healthz
```

Register a bot through the [admin API](src/apps/telegram/bots/routers/admin/accounts.py) and point its [managed webhook](src/apps/telegram_ui/updates/routers/inbox.py) at your HTTPS reverse proxy. Use the [deployment configuration template](deploy/config.example.yml) for runtime settings. File delivery through Telegram's public Bot API supports files up to 50 MB.

## Capabilities

| Area | What Downloader supports |
| --- | --- |
| **YouTube** | Videos, Shorts, audio and search. |
| **Instagram** | Photo and video posts, ordered carousels, Reels, stories and highlights. |
| **X and Pinterest** | X posts and recorded Spaces, Pinterest pins and search. |
| **SoundCloud, Spotify and Radio Javan** | Audio and supported collections, including SoundCloud search and matching full audio for Spotify tracks. |
| **TikTok and public media** | TikTok videos, direct files, public pages and supported HLS/DASH streams. |
| **Telegram** | Configurable bots, search, download tracking, channel membership requirements and confirmed delivery reports. |
| **Mini App API** | Telegram sign-in, search, membership checks and owner-scoped download progress. |

Downloads run in the background through PostgreSQL, a transactional outbox and NATS JetStream. Confirmed Telegram files contribute to counts and transfer totals. A delivery whose outcome is unknown is not automatically resent. Source availability and authentication depend on the provider.

## Development

Use Python 3.13, a C compiler and Docker Compose. FFmpeg and Deno are needed for supported media processing and extraction paths outside the packaged runtime.

```bash
python3.13 -m venv .venv
.venv/bin/pip install -e '.[dev,tasks]'
bash scripts/ci/check.sh
```

For a source run, copy [the sample configuration](config.yml.sample), configure PostgreSQL with the `permuteseq` extension and use the following commands. Start the events, outbox, worker and scheduler processes as defined in [Compose](deploy/compose.yml) to process downloads and deliver files.

```bash
cp config.yml.sample config.yml
export PAPILIO_CONFIG="$PWD/config.yml"
.venv/bin/alembic upgrade head
.venv/bin/uvicorn src.entrypoints.api:app --host 127.0.0.1 --port 8080
```

## Releases

The [Checks workflow](.github/workflows/check.yml) runs lint, typing, integration tests and the installer smoke test. It builds a Linux amd64 installer, offline image archive, registry-based Compose bundle and CPython 3.13 wheel with SHA-256 files. Build the same artifacts locally with `bash scripts/ci/package.sh`.

The [release workflow](.github/workflows/release.yml) publishes the checked artifacts and container images from a successful check of the selected `main` commit. Supply the matching version tag, check run ID and release notes when dispatching it.

The current package runs the backend and Telegram bot. The admin panel and Telegram Mini App frontend are separate deliverables and are not part of this package.

## License

Papilio Downloader is licensed under the [GNU General Public License version 3](LICENSE). Third-party software and source service marks retain their respective licenses and ownership.
