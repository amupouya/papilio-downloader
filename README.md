# Papilio Downloader

An independent Telegram media downloader: send one supported public link and
receive its complete file in the chat.

## Current slice

- Public HTTP(S) direct-file links, up to **20 MB per file**.
  A complete 10-minute-35-second public MP4 (11,854,670 bytes, video and audio)
  was verified on the deployment host with the released image on 2026-10-12.
  Its content length, SHA-256 and ffprobe duration matched the downloaded file;
  this source-file test does not prove a live Telegram upload of that video.
- Instagram videos and SoundCloud tracks through a bounded yt-dlp
  adapter. Complete downloads were verified locally and on the deployment host
  for a reel, a three-video post and a full SoundCloud track.
- YouTube extraction uses a pinned Deno runtime. One complete 213-second video
  with video and audio was verified on the deployment host. Several other
  samples, including longer videos, required login. This is sample-specific
  verification, not a promise that every public YouTube video works.
- Each request has an editable status card with whole-download progress,
  collection counts, refresh and cancellation. The Persian interface includes
  a home menu, paginated download history and quota, using the supplied artwork.
- Progress survives process restarts in MySQL. Known byte totals produce a
  byte-weighted collection percentage; otherwise collections use an explicitly
  labelled item-based percentage. A file with unknown length shows received
  bytes until its total becomes known. Completion requires file verification.
  Progress edits are bounded and processed separately from transfer callbacks,
  so a slow Telegram edit does not hold up the download.
- Format selection chooses a complete video/audio combination within the
  transfer budget when size estimates permit; actual byte limits still apply.
  Videos are never shortened to fit. A download percentage is not an upload
  percentage or proof of Telegram delivery.
- Durable, idempotent admission and leased jobs in MySQL.
- Free 5 GB per anchored 30-day period, with atomic reservation and receipt-based
  consumption. Reservations use the maximum file size until delivery settles.
- Public-address checks at URL validation, DNS resolution and redirects;
  streaming limits, complete-length checks and SHA-256 artifact verification.
- Unknown Telegram sends retain their artifact and quota hold and are never
  automatically repeated. Administrative reconciliation is not implemented yet.

Multi-video posts are delivered as a complete ZIP, with at most 50 items and
20 MB total. Larger collections fail explicitly rather than being truncated.

This is a test slice. Spotify full-track download, photo-only collections, resumable transfers,
paid subscriptions, automatic unknown-send reconciliation and source benchmarks
are pending. An ordinary website page is not treated as a downloadable file.

## Architecture

The backend uses Papilio API/bootstrap/DI, MySQLProvider, request-scoped
MySQLUnitOfWork, typed MySQLRepository subclasses and short @transactional use
cases. Persistence models use Papilio entity/field conventions; their mapped
BaseTable subclasses live in each module's infrastructure layer. Alembic owns
schema revisions. Papilio Tasks transports leased work through dedicated Redis.

API, transfer workers, scheduling and Telegram run as separate processes.
The bot owns Telegram updates and calls; it uses authenticated shared contracts
and receives no MySQL or Redis credentials. Network calls, extraction and
Telegram uploads run outside database transactions.

```text
api/src/apps/                Backend process composition
api/src/config/              Validated Papilio settings and infrastructure DI
api/src/modules/*/domain/    Models and pure policy
api/src/modules/*/app/       Use cases and transaction boundaries
api/src/modules/*/interfaces.py Capability-owned application/infrastructure ports
api/src/modules/*/infra/     Papilio repositories and external adapters
api/src/modules/*/routers/   Thin HTTP boundaries
api/migrations/             Alembic revisions
bots/downloader_bot/         Independent aiogram Telegram gateway
packages/contracts/         Shared wire contracts
```

## Development

Use Python 3.13+ and the pinned requirements:

```bash
python3.13 -m venv .venv
.venv/bin/pip install -r api/requirements.lock -r bots/requirements.lock
.venv/bin/pip install --no-deps ./packages/contracts ./api ./bots
.venv/bin/pip install pytest==9.0.3 pytest-asyncio==1.3.0
PYTHONPATH=api:bots:packages/contracts .venv/bin/pytest tests -q
```

Real MySQL integration tests require an isolated database named `downloader_test`
and `PD_TEST_DATABASE_URL`; they clean only that explicitly selected test schema.
Apply the initial revision to that schema before running the integration suite:

```bash
PD_DATABASE_URL="$PD_TEST_DATABASE_URL" PYTHONPATH=api:packages/contracts \
  .venv/bin/python -m src.apps.initialize
```

Verification: **54 tests passed**, including policy and real MySQL/API tests for the progress migration,
durable progress, pagination, owner checks and event-loop responsiveness in
addition to admission, quota and delivery. Ruff, Pyright and dependency checks passed.
Tests cover duplicate admission, rollback, concurrent quota, ownership, stale
workers, delivery uncertainty and private-address rejection. Controlled delivery
ports in tests do not prove a live Telegram upload.

Extractor children receive no bot/database secrets, validate public DNS and
socket destinations, and use one HTTP handler. Network media fetching uses native
Python downloaders; FFmpeg merges and probes local files with network protocols
disabled. Downloads have byte/time/disk limits and cancellation kills the whole
extractor process group. Duration checks reject truncated media when the source
provides its full duration. Spotify has no extractor in the pinned yt-dlp release;
previews or tracks from another source are not presented as Spotify originals.

Application ports separate source routing, delivery outcomes and artifact
cleanup from their network/disk adapters. Download state transitions and
admission policies belong to application code; repositories execute typed
queries and mutations. Extractor process monitoring and disk hashing run off
the event loop; database work and progress callbacks stay on their owning loop.

## Test deployment

The Compose project is `papilio-downloader`, with independent Redis/artifact
volumes. It connects to an existing MySQL server through `PD_MYSQL_NETWORK`, using
its own `papilio_downloader` schema and account. It does not publish internal
ports. Configure the dedicated credentials from .env.example privately, ensure
the shared MySQL network/account exist, then use:

```bash
docker compose --env-file /path/to/private/runtime.env up -d --build
```

For a source-only release with **unchanged dependency manifests**, the Dockerfiles
under `deploy/` can reuse a verified previous runtime image through
`PD_BASE_IMAGE`, with `PD_RELEASE` set to the new commit. Compare both lockfiles
and all package manifests against the parent commit first. Build from committed
source, run the Alembic initializer before starting the new processes, and check
image revision labels and health. Retain the previous images for rollback. The
progress migration preserves existing rows and supplies defaults for old writers;
rolling back application images does not roll back database state.

The Telegram gateway uses long polling and takes over the configured token's
webhook without discarding pending updates. This affects only that configured
bot. The default test deployment allows one worker task and one
Telegram upload; these are limits, not measured production capacity.

## Repository policy

README is the only published documentation. Other design documents, contributor
instructions, agent working files, private settings and downloaded media remain
local and are excluded from Git and Docker build contexts. Application source,
tests and runtime infrastructure are published here.
