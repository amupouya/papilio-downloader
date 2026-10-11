# Papilio Downloader

An independent Telegram media downloader built around a simple flow: send a
supported public link and receive its complete media in the chat.

This repository is at the foundation stage. Download engines, persistence,
Telegram delivery and subscriptions are not implemented or deployed yet.
There is no connection to the retired `amu-downloader` deployment.

## Architecture

The backend owns download jobs, source adapters, delivery orchestration,
storage and billing. API, workers and recovery run as separate processes.
The Telegram gateway owns updates, menus and Telegram calls; it communicates
with the backend through authenticated contracts and has no database access.
Shared contracts are a separate package without backend or bot dependencies.

Within a backend capability, `domain` contains pure policies and invariants,
`app` contains use cases, `interfaces.py` defines ports, and `infra` implements
database, HTTP and subprocess integrations. Composition roots wire dependencies.
Modules communicate through deliberate public interfaces.

```text
api/src/                 Backend composition and capability modules
bots/downloader_bot/     Telegram gateway
packages/contracts/     Shared wire contracts
deploy/                 Independent production release infrastructure
tests/                  Policy and integration verification
```

The target stack is Python 3.13+, Papilio, aiogram, MySQL, Papilio Tasks and
Redis, with bounded yt-dlp/gallery-dl adapters and FFmpeg for media assembly.
Provider support will be published after real verification. Paid checkout
will remain disabled until pricing, quota accounting and Stars settlement
are implemented and tested.

## Development

The initial domain and contracts use only the Python standard library.

```bash
PYTHONPATH=api:packages/contracts python3 -m unittest discover -s tests -v
```

The first domain slice defines Free/Pro/Plus/VIP quota sizes in decimal bytes
and guarded job state transitions. It does not yet reserve or charge quota.
Application runtime entry points and production deployment are pending.

## Repository policy

README is the only documentation published in Git. Other design documents,
contributor instructions, agent working files, private settings and downloaded
media stay local and are excluded from both Git and Docker build contexts.
Application source, tests and runtime infrastructure belong in this repository.
