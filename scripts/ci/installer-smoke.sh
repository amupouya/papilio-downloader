#!/usr/bin/env bash
set -euo pipefail

installer=$(realpath "$1")
archive=$(realpath "$2")
work=$(mktemp -d)
directory="$work/downloader"
cleanup() {
  if [[ -f "$directory/compose.yml" && -f "$directory/release.env" ]]; then
    (
      cd "$directory"
      docker compose --env-file .env --env-file release.env down -v --timeout 8
    ) >/dev/null 2>&1 || true
  fi
  rm -rf -- "$work"
}
trap cleanup EXIT

printf 'invalid archive\n' > "$work/invalid.tar.gz"
printf '%064d\n' 0 > "$work/invalid.tar.gz.sha256"
if bash "$installer" --yes --directory "$work/invalid" --archive "$work/invalid.tar.gz" \
  > "$work/invalid.log" 2>&1; then
  echo "The installer accepted an invalid archive." >&2
  exit 1
fi
grep -Fq 'Release archive checksum mismatch' "$work/invalid.log"

port=$(python3 -c 'import socket; s=socket.socket(); s.bind(("127.0.0.1", 0)); print(s.getsockname()[1])')
if ! bash "$installer" --yes --directory "$directory" --archive "$archive" --port "$port"; then
  if [[ -f "$directory/install.log" ]]; then tail -n 80 "$directory/install.log"; fi
  exit 1
fi
curl --noproxy '*' -fsS --max-time 5 "http://127.0.0.1:$port/healthz" | grep -Fq '"status":"ok"'
cd "$directory"
compose=(docker compose --env-file .env --env-file release.env)
for service in api events outbox worker scheduler; do
  container=$("${compose[@]}" ps -q "$service")
  [[ -n "$container" && $(docker inspect -f '{{.State.Status}}:{{.RestartCount}}' "$container") == running:0 ]]
done
"${compose[@]}" exec -T api papilio-downloader --help >/dev/null
"${compose[@]}" exec -T api deno --version >/dev/null
"${compose[@]}" exec -T api ffmpeg -version >/dev/null
"${compose[@]}" exec -T events test -w /var/lib/downloader
"${compose[@]}" exec -T api python -c 'from src.apps.core.storage.files.infra.native import xor; assert xor.__file__'
[[ $("${compose[@]}" exec -T postgres psql -U downloader -d downloader -Atc 'SELECT backend FROM tbl_storage_configs') == local ]]
sha256sum config.yml .env > "$work/config.sha256"
bash "$installer" --yes --directory "$directory" --archive "$archive"
sha256sum -c "$work/config.sha256"
