#!/usr/bin/env bash
set -euo pipefail

archive=$(realpath "${1:?Usage: compose-smoke.sh COMPOSE_ARCHIVE}")
version=${archive##*/papilio-downloader-}
version=${version%-linux-amd64-compose.tar.gz}
[[ $version =~ ^[0-9]+\.[0-9]+\.[0-9]+$ ]]
fixture=$(mktemp -d)
cleanup() {
  if [[ -s $fixture/papilio-downloader/.env ]]; then
    "${compose[@]}" down --volumes --remove-orphans >/dev/null
  fi
  if [[ -n ${registry_id:-} ]]; then docker stop "$registry_id" >/dev/null; fi
  rm -rf -- "$fixture"
}
trap cleanup EXIT

(cd "$(dirname "$archive")" && sha256sum --strict -c "${archive##*/}.sha256")
tar -xzf "$archive" -C "$fixture"
project=$fixture/papilio-downloader
compose=(docker compose --project-directory "$project" --env-file "$project/.env"
  --env-file "$project/release.env" -f "$project/compose.yml")
test ! -e "$project/images.tar"
grep -Fx "DOWNLOADER_IMAGE=ghcr.io/${GITHUB_REPOSITORY:-amupouya/papilio-downloader}:$version" "$project/release.env"

registry_id=$(docker run --rm -d -p 127.0.0.1::5000 registry:3)
export PAPILIO_REGISTRY="$(docker port "$registry_id" 5000/tcp)/papilio-downloader"
for attempt in {1..20}; do
  if curl -fs "http://${PAPILIO_REGISTRY%/*}/v2/" >/dev/null; then break; fi
  sleep 1
done
curl -fs "http://${PAPILIO_REGISTRY%/*}/v2/" >/dev/null
bash scripts/ci/registry.sh "$version"
sed -i "s|ghcr.io/[^=]*:|$PAPILIO_REGISTRY:|" "$project/release.env"
port=$(python3 - <<'PY'
import socket
with socket.socket() as listener:
    listener.bind(("127.0.0.1", 0))
    print(listener.getsockname()[1])
PY
)
(cd "$project" && bash prepare.sh config.example.yml "$port")
"${compose[@]}" up -d --wait --wait-timeout 160
base="http://127.0.0.1:$port"
[[ $(curl -fsS "$base/healthz") == ok ]]
[[ $(curl -sS -o /dev/null -w '%{http_code}' "$base/api/admin/users") == 401 ]]
curl -fsS "$base/mini-app/" | grep -F '/mini-app/assets/'
[[ $("${compose[@]}" exec -T postgres psql -U downloader -d downloader -Atc \
  'SELECT backend FROM tbl_storage_configs') == local ]]
printf '\nVerified registry pulls and a manual Compose installation including migrations.\n'

# Reuse the running fixture as a previous installer-managed deployment. Only
# the candidate web service is broken. The database must remain untouched.
touch "$project/.install.lock"
printf '%s\n' "$version" > "$project/current"
cp "$project/compose.yml" "$fixture/previous.yml"
cp "$project/config/config.yml" "$fixture/previous-config.yml"
IFS=. read -r major minor patch <<< "$version"
next="$major.$minor.$((patch + 1))"
mkdir -p "$fixture/broken/papilio-downloader"
candidate=$fixture/broken/papilio-downloader
cp "$project/"{compose.yml,config.example.yml,release.env,prepare.sh} "$candidate/"
printf '%s\n' "$next" > "$candidate/VERSION"
sed -i '/^  web:$/,/^volumes:$/ {
  s/restart: unless-stopped/restart: "no"/
  /^  web:$/a\    command: ["/bin/false"]
}' "$candidate/compose.yml"
broken="papilio-downloader-$next-linux-amd64-compose.tar.gz"
(
  cd "$fixture/broken"
  tar -czf "$broken" papilio-downloader
  sha256sum "$broken" > "$broken.sha256"
)
if bash "$project/install.sh" --yes --directory "$project" --archive "$fixture/broken/$broken" > "$fixture/upgrade.log" 2>&1; then
  printf 'The installer accepted an unhealthy upgrade.\n' >&2
  exit 1
fi
grep -F 'Restoring the previous Compose deployment' "$fixture/upgrade.log"
cmp "$fixture/previous.yml" "$project/compose.yml"
cmp "$fixture/previous-config.yml" "$project/config/config.yml"
[[ $(< "$project/current") == "$version" ]]
[[ $(curl -fsS "$base/healthz") == ok ]]
printf 'Verified recovery from an unhealthy upgrade with an unchanged database revision.\n'
