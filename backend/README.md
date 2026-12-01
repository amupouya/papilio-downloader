# Papilio Downloader Backend

The Python package runs the media download API, background workers and Telegram bot. The bot's update handlers and the Mini App API live in this package. Browser applications are separate.

## Quick start

Run the commands in this guide from this directory. Use Python 3.13 and a C compiler to install from source. Provision PostgreSQL with the `permuteseq` extension, NATS with JetStream, and Redis separately. Install FFmpeg and Deno for supported media processing and extraction paths.

```bash
python3.13 -m venv .venv
source .venv/bin/activate
python -m pip install '.[tasks]'
cp config.yml.sample config.yml
export PAPILIO_CONFIG="$PWD/config.yml"
```

Edit `config.yml` for your services and credentials using the [sample configuration](config.yml.sample). For an existing installation, retain its configuration and data. Use absolute paths to the existing configuration and storage when changing the working directory.

Apply the migrations, create the owner account and start the API.

```bash
alembic upgrade head
python -m scripts.seed.run telegram
papilio-downloader users owner
uvicorn src.entrypoints.api:app --host 127.0.0.1 --port 8080
```

Telegram seeds are separate from migrations. They insert the initial welcome
table, messages and button styles once without replacing a bot's saved appearance.

Run each of the following in a separate process with the same configuration to process downloads and deliver files.

```bash
papilio_tasks events run src.entrypoints.events:app
faststream run src.entrypoints.outbox:app
taskiq worker --workers 1 src.entrypoints.scheduler:broker
taskiq scheduler src.entrypoints.scheduler:beat
```

The API sends new download jobs directly to NATS after committing their records. It does not wait for broker or worker acknowledgment. A request can be lost if the API stops between commit and publication. Keep the outbox relay running for Telegram administration and confirmed-delivery statistics.

Select a storage backend through the [storage admin API](src/apps/core/storage/configs/routers/admin/settings.py). Register a bot through the [bot admin API](src/apps/telegram/connections/bots/routers/admin/accounts.py) and point its [managed webhook](src/apps/telegram_ui/updates/routers/inbox.py) at your HTTPS reverse proxy. File delivery through Telegram's public Bot API supports files up to 50 MB.

For larger originals, install the [official Telegram Bot API server](https://github.com/tdlib/telegram-bot-api#usage) and save the shared application credentials under **Telegram bots → Bot API** in the admin panel. The backend encrypts the hash using `crypto.encryption_key`. Run `papilio-downloader telegram run-bot-api` to launch the server on loopback with the latest saved credentials. Restart that process after rotating the application credentials.

Set `telegram_api.local_url` and raise `storage.max_file_size` in the [sample configuration](config.yml.sample). Local mode supports uploads up to 2000 MB and continues to use the registered bot token. Bot API file paths must be readable at the same absolute paths by the backend for features such as emoji previews.

When moving an existing cloud bot, follow [Telegram's migration procedure](https://github.com/tdlib/telegram-bot-api#moving-a-bot-to-a-local-server) before switching all backend processes to the local endpoint. Set its managed webhook from the local connection.

For supported links, the bot offers the original file, video resolution ceilings, original audio, and MP3 options. Use `/quality` to save a default. The worker selects a suitable source rendition when available and copies compatible tracks without re-encoding. Explicit resizing and MP3 encoding can change fidelity.

## Development

Install the development dependencies and run the same checks as CI.

```bash
python3.13 -m venv .venv
.venv/bin/pip install -e '.[dev,tasks]'
bash scripts/ci/check.sh
```

Integration tests use separately provisioned services. Set `PAPILIO_TEST_POSTGRES_DSN` to a migrated test database and set `PAPILIO_TEST_NATS_URL` and `PAPILIO_TEST_REDIS_URL` to isolated services before running them.

```bash
.venv/bin/python -m pytest tests/integration
```

Build the backend wheel from this directory with `.venv/bin/python -m pip wheel --no-deps --wheel-dir dist .`.

## License

This package is licensed under the [GNU General Public License version 3](LICENSE).
