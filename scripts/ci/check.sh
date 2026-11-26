#!/usr/bin/env bash
set -euo pipefail

cd "$(git rev-parse --show-toplevel)"
python_bin=${PYTHON:-.venv/bin/python}
"$python_bin" -m ruff check src tests migrations deploy
"$python_bin" -m ruff format --check src tests migrations deploy
"$python_bin" -m pyright

work=$(mktemp -d)
tag="papilio-downloader-test-postgres:${work##*.}"
db= nats= redis=
own_image=false
cleanup() {
  for container in "$redis" "$nats" "$db"; do
    if [[ -n "$container" ]]; then docker rm -f "$container" >/dev/null 2>&1 || true; fi
  done
  if [[ "$own_image" == true ]]; then docker image rm "$tag" >/dev/null 2>&1 || true; fi
  rm -rf -- "$work"
}
trap cleanup EXIT

postgres=${DOWNLOADER_TEST_POSTGRES_IMAGE:-$tag}
if [[ "$postgres" == "$tag" ]]; then
  docker build --platform linux/amd64 --build-arg DEBIAN_MIRROR -f deploy/Dockerfile.postgres -t "$tag" .
  own_image=true
fi
password=test-only-downloader
db=$(docker run --rm -d -p 127.0.0.1::5432 -e POSTGRES_USER=downloader \
  -e POSTGRES_DB=downloader -e POSTGRES_PASSWORD="$password" "$postgres")
nats=$(docker run --rm -d -p 127.0.0.1::4222 nats:2.12-alpine -js)
redis=$(docker run --rm -d -p 127.0.0.1::6379 redis:8-bookworm)
for attempt in {1..30}; do
  if docker exec "$db" pg_isready -h 127.0.0.1 -U downloader -d downloader >/dev/null; then break; fi
  if (( attempt == 30 )); then docker logs "$db"; exit 1; fi
  sleep 1
done

db_address=$(docker port "$db" 5432/tcp)
export PAPILIO_TEST_POSTGRES_DSN="postgresql+asyncpg://downloader:$password@$db_address/downloader"
export PAPILIO_TEST_NATS_URL="nats://$(docker port "$nats" 4222/tcp)"
export PAPILIO_TEST_REDIS_URL="redis://$(docker port "$redis" 6379/tcp)/0"
export PAPILIO_CONFIG="$work/config.yml"
sed "s|postgresql+asyncpg://downloader@127.0.0.1:5432/downloader|$PAPILIO_TEST_POSTGRES_DSN|" \
  config.yml.sample > "$PAPILIO_CONFIG"
"$python_bin" -m alembic upgrade head
"$python_bin" -m pytest -q tests/integration/apps/core/storage/files tests \
  --ignore=tests/integration/apps/core/storage/files
