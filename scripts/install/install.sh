#!/usr/bin/env bash
set -Eeuo pipefail
umask 077

release_version='' # Set by the release packager.
release_repository='stupidprogrammer4/papilio-downloader' # Set by the release packager.
directory=/opt/papilio-downloader
archive=
compose_only=false
port=
yes=false

usage() {
  cat <<'HELP'
Papilio Downloader installer for Linux amd64

  --yes               Install or update without asking
  --directory PATH    Absolute installation path (default /opt/papilio-downloader)
  --archive FILE          Offline archive with its adjacent .sha256 file
  --compose-archive FILE  Lightweight archive that pulls the published images
  --port NUMBER       Loopback HTTP port (default 8080)
  --help              Show this help
HELP
}

fail() {
  printf 'Error: %s\n' "$*" >&2
  if [[ -n ${log:-} ]]; then
    printf 'Installation log: %s\n' "$log" >&2
  fi
  exit 1
}

fetch() {
  curl --disable --fail --silent --show-error --location --proto '=https' \
    --proto-redir '=https' --connect-timeout 15 --max-time 900 --retry 2 \
    --output "$2" -- "$1"
}

install_docker() {
  [[ $(id -u) == 0 ]] || fail "Run as root to install Docker."
  [[ -r /etc/os-release ]] || fail "Install Docker Engine and Compose first."
  # shellcheck source=/etc/os-release
  . /etc/os-release
  case "${ID:-}" in
    ubuntu|debian) ;;
    *) fail "Automatic Docker setup supports Debian and Ubuntu." ;;
  esac
  suite=${UBUNTU_CODENAME:-${VERSION_CODENAME:-}}
  [[ "$suite" =~ ^[a-z0-9]+$ ]] || fail "Cannot identify the apt release."
  apt-get update
  apt-get install -y --no-install-recommends ca-certificates
  if ! grep -qsF "download.docker.com/linux/$ID" \
    /etc/apt/sources.list /etc/apt/sources.list.d/*.list /etc/apt/sources.list.d/*.sources; then
    install -d -m 0755 /etc/apt/keyrings
    fetch "https://download.docker.com/linux/$ID/gpg" "$work/docker.asc"
    install -m 0644 "$work/docker.asc" /etc/apt/keyrings/papilio-docker.asc
    cat > /etc/apt/sources.list.d/papilio-docker.sources <<APT
Types: deb
URIs: https://download.docker.com/linux/$ID
Suites: $suite
Components: stable
Architectures: amd64
Signed-By: /etc/apt/keyrings/papilio-docker.asc
APT
  fi
  apt-get update
  if command -v docker >/dev/null; then
    apt-get install -y --no-install-recommends docker-compose-plugin
  else
    apt-get install -y --no-install-recommends docker-ce docker-ce-cli containerd.io docker-compose-plugin
  fi
}

secret() {
  od -An -N32 -tx1 /dev/urandom | tr -d ' \n'
}

while (( $# )); do
  case "$1" in
    --yes) yes=true; shift ;;
    --help|-h) usage; exit 0 ;;
    --directory|--archive|--compose-archive|--port)
      (( $# >= 2 )) || fail "$1 needs a value."
      case "$1" in
        --directory) directory=$2 ;;
        --archive|--compose-archive)
          [[ -z "$archive" ]] || fail "Choose one archive."
          archive=$2
          if [[ "$1" == --compose-archive ]]; then compose_only=true; fi
          ;;
        --port) port=$2 ;;
      esac
      shift 2
      ;;
    *) fail "Unknown option $1. Use --help." ;;
  esac
done

[[ "$(uname -s)/$(uname -m)" == Linux/x86_64 ]] || fail "Linux amd64 is required."
[[ "$directory" == /* && "$directory" != / ]] || fail "Use an absolute installation directory."
if [[ -n "$port" ]]; then
  [[ "$port" =~ ^[0-9]{1,5}$ ]] && (( 10#$port > 0 && 10#$port <= 65535 )) || fail "Invalid HTTP port."
  port=$((10#$port))
fi

for executable in curl tar sha256sum flock od; do
  command -v "$executable" >/dev/null || fail "$executable is required."
done

if [[ "$yes" != true ]]; then
  [[ -t 0 ]] || fail "Use --yes when running without a terminal."
  read -r -p "Install or update Papilio Downloader in $directory? [y/N] " answer
  [[ "$answer" == [yY] || "$answer" == [yY][eE][sS] ]] || exit 0
fi

install -d -m 0700 -- "$directory"
directory=$(cd "$directory" && pwd -P)
exec 9>"$directory/.install.lock"
flock -n 9 || fail "Another installation is using $directory."
log="$directory/install.log"
: > "$log"
work=$(mktemp -d)
trap 'rm -rf -- "$work"' EXIT
trap 'fail "Installation failed at line $LINENO."' ERR

printf '[1/4] Verify release archive\n'
offline=false
if [[ -n "$archive" ]]; then
  if [[ "$compose_only" == false ]]; then offline=true; fi
  [[ -r "$archive" && -r "$archive.sha256" ]] || fail "The archive and its .sha256 file are required."
else
  [[ "$release_version" =~ ^[0-9]+\.[0-9]+\.[0-9]+$ ]] || fail "Use a versioned release installer or pass --archive."
  bundle="papilio-downloader-$release_version-linux-amd64.tar.gz"
  archive="$work/$bundle"
  url="https://github.com/$release_repository/releases/download/v$release_version/$bundle"
  fetch "$url.sha256" "$archive.sha256"
  fetch "$url" "$archive"
fi
read -r wanted _ < "$archive.sha256"
[[ "$wanted" =~ ^[a-f0-9]{64}$ ]] || fail "Invalid SHA-256 file."
actual=$(sha256sum < "$archive")
[[ "${actual%% *}" == "$wanted" ]] || fail "Release archive checksum mismatch."
for member in version compose.yml config.example.yml release.env; do
  tar --occurrence=1 -xOzf "$archive" "papilio-downloader/$member" > "$work/$member"
done
version=$(cat "$work/version")
[[ "$version" =~ ^[0-9]+\.[0-9]+\.[0-9]+$ ]] || fail "The archive does not contain a valid version."
[[ -z "$release_version" || "$release_version" == "$version" ]] || fail "The archive does not match this installer."

printf '[2/4] Prepare Docker\n'
if ! command -v docker >/dev/null || ! docker compose version >/dev/null 2>&1; then
  [[ "$offline" == false ]] || fail "Offline installation requires Docker Engine and Compose."
  install_docker >> "$log" 2>&1
fi
docker info >> "$log" 2>&1 || fail "Docker is unavailable. Start the Docker service and check permissions."
pull_policy=always
if [[ "$compose_only" == false ]]; then
  tar --occurrence=1 -xOzf "$archive" papilio-downloader/images.tar.gz | docker load >> "$log" 2>&1
  pull_policy=never
fi

printf '[3/4] Prepare settings\n'
if [[ -f "$directory/.env" && -f "$directory/config.yml" ]]; then
  cp -- "$directory/.env" "$work/settings.env"
elif [[ ! -e "$directory/.env" && ! -e "$directory/config.yml" ]]; then
  password=$(secret)
  project=$(printf '%s' "$directory" | sha256sum | cut -c 1-12)
  printf 'COMPOSE_PROJECT_NAME=papilio-downloader-%s\nDOWNLOADER_PORT=%s\nPOSTGRES_PASSWORD=%s\n' \
    "$project" "${port:-8080}" "$password" > "$work/settings.env"
  sed -e "s/@DB_PASSWORD@/$password/g" \
      -e "s/@ENCRYPTION_KEY@/$(secret)/g" \
      -e "s/@PASSWORD_SALT@/$(secret)/g" \
      -e "s/@JWT_SECRET@/$(secret)/g" \
      -e "s/@API_SECRET@/$(secret)/g" \
      "$work/config.example.yml" > "$work/config.yml"
  # The containing directory is private; the unprivileged API can read the mount.
  install -m 0644 "$work/config.yml" "$directory/config.yml"
else
  fail "Restore both .env and config.yml from the same installation."
fi
if [[ -n "$port" ]]; then
  sed -i '/^DOWNLOADER_PORT=/d' "$work/settings.env"
  printf 'DOWNLOADER_PORT=%s\n' "$port" >> "$work/settings.env"
fi
port=$(sed -n 's/^DOWNLOADER_PORT=//p' "$work/settings.env")
[[ "$port" =~ ^[0-9]{1,5}$ ]] || fail "The installation .env needs a valid DOWNLOADER_PORT."

unset COMPOSE_PROJECT_NAME DOWNLOADER_IMAGE DOWNLOADER_POSTGRES_IMAGE POSTGRES_PASSWORD DOWNLOADER_PORT
docker compose --project-directory "$directory" \
  --env-file "$work/settings.env" --env-file "$work/release.env" \
  --file "$work/compose.yml" config --quiet >> "$log" 2>&1
install -m 0600 "$work/settings.env" "$directory/.env"
install -m 0644 "$work/compose.yml" "$work/release.env" "$work/version" "$directory"

printf '[4/4] Migrate and start services\n'
cd "$directory"
compose=(docker compose --env-file .env --env-file release.env)
if ! "${compose[@]}" up -d --pull "$pull_policy" --wait --wait-timeout 120 >> "$log" 2>&1; then
  "${compose[@]}" logs --tail 40 >> "$log" 2>&1 || true
  fail "The services did not become ready."
fi
curl --disable --noproxy '*' -fsS --max-time 5 "http://127.0.0.1:$port/healthz" >> "$log"
printf '\nPapilio Downloader %s is running.\nHealth: http://127.0.0.1:%s/healthz\nInstallation log: %s\n' "$version" "$port" "$log"
printf 'Create the first administrator with docker compose --env-file .env --env-file release.env exec api papilio-downloader users owner\n'
