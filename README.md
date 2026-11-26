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

Use Python 3.13 and a C compiler to install from source. Provision PostgreSQL with the `permuteseq` extension, NATS with JetStream, and Redis separately. Install FFmpeg and Deno for supported media processing and extraction paths.

```bash
python3.13 -m venv .venv
source .venv/bin/activate
python -m pip install '.[tasks]'
cp config.yml.sample config.yml
export PAPILIO_CONFIG="$PWD/config.yml"
```

Edit `config.yml` for your services and credentials using the [sample configuration](config.yml.sample). Apply the migrations, create the owner account and start the API.

```bash
alembic upgrade head
papilio-downloader users owner
uvicorn src.entrypoints.api:app --host 127.0.0.1 --port 8080
```

Run each of the following in a separate process with the same configuration to process downloads and deliver files.

```bash
papilio_tasks events run src.entrypoints.events:app
faststream run src.entrypoints.outbox:app
taskiq worker --workers 1 src.entrypoints.scheduler:broker
taskiq scheduler src.entrypoints.scheduler:beat
```

Select a backend through the [storage admin API](src/apps/core/storage/configs/routers/admin/records.py). Register a bot through the [bot admin API](src/apps/telegram/bots/routers/admin/accounts.py) and point its [managed webhook](src/apps/telegram_ui/updates/routers/inbox.py) at your HTTPS reverse proxy. File delivery through Telegram's public Bot API supports files up to 50 MB.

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

Install the development dependencies and run the same checks as CI.

```bash
.venv/bin/pip install -e '.[dev,tasks]'
bash scripts/ci/check.sh
```

Database and broker integration tests use separately provisioned test services. Set `PAPILIO_TEST_POSTGRES_DSN` to a migrated test database and set `PAPILIO_TEST_NATS_URL` and `PAPILIO_TEST_REDIS_URL` to isolated services before running them.

```bash
.venv/bin/python -m pytest tests/integration
```

## Releases

The [Checks workflow](.github/workflows/check.yml) runs lint, typing and unit tests. It builds a Linux amd64 wheel for CPython 3.13 with a SHA-256 checksum. Build a wheel locally with `.venv/bin/python -m pip wheel --no-deps --wheel-dir dist .`.

The [release workflow](.github/workflows/release.yml) publishes the checked wheel and checksum from a successful check of the selected `main` commit. Supply the matching version tag, check run ID and release notes when dispatching it.

The current package runs the backend and Telegram bot. The admin panel and Telegram Mini App frontend are separate deliverables and are not part of this package.

## License

Papilio Downloader is licensed under the [GNU General Public License version 3](LICENSE). Third-party software and source service marks retain their respective licenses and ownership.
