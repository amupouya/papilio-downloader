#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname -- "${BASH_SOURCE[0]}")"
root=$PWD
export PATH="$root/.venv/bin:$root/native/bin:$PATH"
export PAPILIO_CONFIG="${PAPILIO_CONFIG:-$root/config/native.yml}"
case ${1:-help} in
  setup)
    umask 077
    python3.13 -m venv .venv
    python -m pip install --no-index --no-deps native/wheels/*.whl
    python -m pip check
    mkdir -p config var/files var/tmp
    if [[ ! -e config/native.yml ]]; then
      config=$(< config.example.yml)
      version=$(< VERSION)
      config=${config//@VERSION@/$version}
      config=${config//@DB_PASSWORD@/REPLACE_WITH_POSTGRES_PASSWORD}
      config=${config//@ENCRYPTION_KEY@/$(openssl rand -hex 32)}
      config=${config//@PASSWORD_SALT@/$(openssl rand -hex 32)}
      config=${config//@JWT_SECRET@/$(openssl rand -hex 32)}
      config=${config//@API_SECRET@/$(openssl rand -hex 32)}
      printf '%s\n' "$config" | sed -e 's/@postgres:/@127.0.0.1:/g' \
        -e 's@//redis:@//127.0.0.1:@' -e 's@//nats:@//127.0.0.1:@' \
        -e 's@/var/lib/downloader/@var/@g' -e 's/host: 0.0.0.0/host: 127.0.0.1/' \
        -e 's/port: 8080/port: 8081/' > config/native.yml
    fi
    printf 'Edit %s for your PostgreSQL, Redis and NATS services before running migrate.\n' "$root/config/native.yml"
    ;;
  migrate)
    alembic -c "$root/.venv/share/papilio-downloader/alembic.ini" upgrade head
    python -m scripts.seed.run telegram
    exec python native/share/initialize.py
    ;;
  owner) exec papilio-downloader users owner ;;
  api) exec uvicorn src.entrypoints.api:app --host 127.0.0.1 --port "${PAPILIO_API_PORT:-8081}" ;;
  events) exec papilio_tasks events run src.entrypoints.events:app ;;
  outbox) exec faststream run src.entrypoints.outbox:app ;;
  worker) exec taskiq worker --workers 1 src.entrypoints.scheduler:broker ;;
  scheduler) exec taskiq scheduler src.entrypoints.scheduler:beat ;;
  web)
    export XDG_CONFIG_HOME="$root/var/caddy/config"
    export XDG_DATA_HOME="$root/var/caddy/data"
    export PAPILIO_WEB_BIND=127.0.0.1
    export PAPILIO_WEBROOT="$root/native/ui"
    export PAPILIO_WEB_LISTEN="${PAPILIO_WEB_LISTEN:-127.0.0.1:8080}"
    export PAPILIO_UPSTREAM="127.0.0.1:${PAPILIO_API_PORT:-8081}"
    exec caddy run --config native/share/Caddyfile --adapter caddyfile
    ;;
  help|-h|--help)
    printf 'Usage: bash native.sh {setup|migrate|owner|api|events|outbox|worker|scheduler|web}\n'
    ;;
  *) printf 'Unknown native command: %s\n' "$1" >&2; exit 2 ;;
esac
