#!/usr/bin/env bash
set -euo pipefail

installer=$(realpath "${1:?Usage: installer-smoke.sh INSTALLER ARCHIVE}")
archive=$(realpath "${2:?Supply the matching release archive}")
fixture=$(mktemp -d)
destination=$fixture/downloader
compose=(docker compose --project-directory "$destination" --env-file "$destination/.env"
  --env-file "$destination/release.env" -f "$destination/compose.yml")

cleanup() {
  if [[ -s $destination/compose.yml ]]; then
    "${compose[@]}" down --volumes --remove-orphans >/dev/null
  fi
  rm -rf -- "$fixture"
}
trap cleanup EXIT

tar -xOzf "$archive" --occurrence=1 papilio-downloader/install.sh | cmp "$installer" -
port=$(python3 - <<'PY'
import socket
with socket.socket() as listener:
    listener.bind(("127.0.0.1", 0))
    print(listener.getsockname()[1])
PY
)
args=(--yes --directory "$destination" --port "$port")
base="http://127.0.0.1:$port"
bash "$installer" "${args[@]}" --archive "$archive"

curl -fsS "$base/" > "$fixture/admin.html"
curl -fsS "$base/mini-app/" > "$fixture/mini-app.html"
grep -F '<script type="module"' "$fixture/admin.html" >/dev/null
grep -F 'src="/mini-app/assets/' "$fixture/mini-app.html" >/dev/null
asset=$(sed -n 's/.*src="\(\/mini-app\/assets\/[^"]*\.js\)".*/\1/p' "$fixture/mini-app.html")
[[ -n $asset ]]
curl -fsS "$base$asset" -o "$fixture/mini-app.js"
grep -F '从链接下载' "$fixture/mini-app.js" >/dev/null
grep -F 'Загрузить по ссылке' "$fixture/mini-app.js" >/dev/null
[[ $(curl -sS -o /dev/null -w '%{http_code}' "$base/api/admin/users") == 401 ]]
[[ $(curl -sS -o /dev/null -w '%{http_code}' -X POST "$base/telegram/bots/1/updates" -d '{}') == 403 ]]
"${compose[@]}" exec -T api deno --version
"${compose[@]}" exec -T api test -w /var/lib/downloader/files
"${compose[@]}" exec -T api ffmpeg -version | sed -n '1p'
[[ $("${compose[@]}" exec -T postgres psql -U downloader -d downloader -Atc \
  "SELECT extversion FROM pg_extension WHERE extname = 'permuteseq'") == 1.2 ]]
[[ $("${compose[@]}" exec -T postgres psql -U downloader -d downloader -Atc \
  'SELECT backend FROM tbl_storage_configs') == local ]]

python3 - "$base" "${compose[@]}" <<'PYTEST'
import json
import secrets
import subprocess
import sys
from urllib.request import Request, urlopen

base, *compose = sys.argv[1:]
mobile = "09000000001"
password = secrets.token_hex(16)
subprocess.run(
    [*compose, "exec", "-T", "api", "papilio-downloader", "users", "owner"],
    input=f"Release\nSmoke\n{mobile}\n{password}\n{password}\n",
    text=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True,
)
request = Request(
    base + "/api/admin/auth/tokens",
    data=json.dumps({"mobile": mobile, "password": password}).encode(),
    headers={"Content-Type": "application/json"},
)
with urlopen(request, timeout=10) as response:
    token = json.load(response)["data"]["access_token"]
request = Request(
    base + "/api/admin/storage/config", headers={"Authorization": f"Bearer {token}"}
)
with urlopen(request, timeout=10) as response:
    assert json.load(response)["data"]["backend"] == "local"
print("Owner creation, sign-in and storage settings verified over the installed API.")
PYTEST

cp "$destination/config/config.yml" "$fixture/original.yml"
cp "$destination/.env" "$fixture/original.env"
before=$("${compose[@]}" ps -q api)
bash "$installer" "${args[@]}" --archive "$archive"
cmp "$fixture/original.yml" "$destination/config/config.yml"
cmp "$fixture/original.env" "$destination/.env"
[[ $(stat -c '%a' "$destination/config") == 700 ]]
[[ $(stat -c '%a' "$destination/.env") == 600 ]]
[[ $(stat -c '%a' "$destination/install.log") == 600 ]]
[[ $("${compose[@]}" ps -q api) == "$before" ]]
bash "$installer" "${args[@]}" > "$fixture/reuse.log"
grep -F 'No download needed' "$fixture/reuse.log"
[[ $("${compose[@]}" ps -q api) == "$before" ]]

mkdir "$fixture/rejected"
invalid=$fixture/rejected/${archive##*/}
ln -s "$archive" "$invalid"
printf '%064d  %s\n' 0 "${archive##*/}" > "$invalid.sha256"
if bash "$installer" "${args[@]}" --archive "$invalid" > "$fixture/rejected.log" 2>&1; then
  printf 'Installer accepted an invalid checksum.\n' >&2
  exit 1
fi
grep -F 'SHA-256 mismatch' "$fixture/rejected.log"
[[ $("${compose[@]}" ps -q api) == "$before" ]]
curl -fsS "$base/healthz"
printf '\nVerified fresh install, frontend assets, API and webhook routing, config preservation and checksum rejection.\n'
