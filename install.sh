#!/usr/bin/env bash
set -euo pipefail

release='' # Set when packaging the standalone installer.
repository='amupouya/papilio-downloader'
directory=/opt/papilio-downloader
docker=(docker --host unix:///var/run/docker.sock)
port=8080
archive=
health_url=
yes=false
registry=false

usage() {
  cat <<'HELP'
Install Papilio Downloader on Linux amd64.
Usage: bash install.sh [--yes] [--directory PATH] [--port PORT]
                       [--health-url URL] [--compose | --archive FILE]

  --yes              Skip the confirmation prompt
  --directory PATH   Persistent installation directory
  --port PORT        Loopback panel port for a new installation
  --health-url URL   Override the readiness URL
  --compose          Download the small GHCR-backed Compose bundle
  --archive FILE     Use a local full or Compose archive with its .sha256 file
HELP
}

fail() { printf 'Error: %s\n' "$*" >&2; exit 1; }

fetch() {
  curl --disable --fail --silent --show-error --location --proto '=https' --proto-redir '=https' \
    --connect-timeout 15 --max-time 600 --retry 2 --output "$2" -- "$1"
}

verify() {
  local sum name actual
  [[ -r $1 && -r $1.sha256 ]] || fail 'The package and its adjacent .sha256 file are required'
  read -r sum name < "$1.sha256"
  [[ $sum =~ ^[a-f0-9]{64}$ && $name == "${1##*/}" ]] || fail 'Invalid release checksum file'
  actual=$(sha256sum < "$1")
  [[ ${actual%% *} == "$sum" ]] || fail "SHA-256 mismatch for $name"
}

docker_setup() {
  (( EUID == 0 )) || fail 'Install Docker Engine and Compose, or rerun with sudo'
  [[ -d /run/systemd/system ]] || fail 'Automatic Docker setup requires systemd'
  # shellcheck source=/dev/null
  . /etc/os-release
  case ${ID:-} in
    ubuntu|debian)
      local suite=${UBUNTU_CODENAME:-${VERSION_CODENAME:-}}
      [[ $suite =~ ^[a-z][a-z0-9]+$ ]] || fail 'A supported apt suite is required'
      if ! grep -qsF "download.docker.com/linux/$ID" /etc/apt/sources.list /etc/apt/sources.list.d/*; then
        install -d -m 0755 /etc/apt/keyrings
        fetch "https://download.docker.com/linux/$ID/gpg" "$scratch/docker.asc"
        install -m 0644 "$scratch/docker.asc" /etc/apt/keyrings/papilio-docker.asc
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
      DEBIAN_FRONTEND=noninteractive apt-get install -y docker-ce docker-ce-cli containerd.io docker-compose-plugin
      ;;
    almalinux|centos|fedora|ol|rhel|rocky)
      local repository=$ID
      case $ID in almalinux) repository=alma ;; ol) repository=oracle ;; esac
      if ! grep -qsFx '[docker-ce-stable]' /etc/yum.repos.d/*.repo; then
        cat > /etc/yum.repos.d/papilio-docker.repo <<RPM
[docker-ce-stable]
name=Docker CE Stable
baseurl=https://download.docker.com/linux/$repository/\$releasever/\$basearch/stable
gpgkey=https://download.docker.com/linux/$repository/gpg
enabled=1
gpgcheck=1
RPM
      fi
      dnf install -y docker-ce docker-ce-cli containerd.io docker-compose-plugin
      ;;
    amzn)
      case ${VERSION_ID:-} in
        2023) dnf install -y docker ;;
        2) amazon-linux-extras install -y docker ;;
        *) fail 'Install Docker Engine manually on this Amazon Linux version' ;;
      esac ;;
    arch) pacman -S --needed --noconfirm docker docker-compose ;;
    opensuse|opensuse-leap|opensuse-tumbleweed|opensuse-slowroll|sles)
      zypper --non-interactive install docker ;;
    *) fail "Install Docker Engine and Compose for ${ID:-this distribution}" ;;
  esac
  systemctl enable --now docker.service
}

ensure_docker() {
  if ! command -v docker >/dev/null; then
    $network_setup || fail 'Offline installation requires Docker Engine and Compose'
    docker_setup
  fi
  if ! "${docker[@]}" info --format '{{.ServerVersion}}' >/dev/null 2>&1; then
    if (( EUID == 0 )) && [[ -d /run/systemd/system ]] &&
        [[ $(systemctl show -p LoadState --value docker.service) == loaded ]]; then
      systemctl enable --now docker.service
    fi
    "${docker[@]}" info --format '{{.ServerVersion}}' >/dev/null ||
      fail 'Cannot reach the local Docker daemon'
  fi
  if "${docker[@]}" compose up --help 2>/dev/null | grep -F -- '--wait' >/dev/null; then return; fi
  $network_setup || fail 'Offline installation requires Docker Compose with --wait support'
  (( EUID == 0 )) || fail 'Install Docker Compose or rerun with sudo'
  fetch 'https://github.com/docker/compose/releases/download/v5.1.4/docker-compose-linux-x86_64' "$scratch/docker-compose"
  printf '%s  %s\n' '33b208d7e76639db742fae84b966cc01dacae58ca3fc4dabbc907045aefdf0c4' \
    "$scratch/docker-compose" | sha256sum --strict -c
  install -D -m 0755 "$scratch/docker-compose" /usr/local/lib/docker/cli-plugins/docker-compose
  "${docker[@]}" compose version
}

ready() {
  local protected=${health_url%/healthz}/api/admin/users
  [[ $(curl -fsS --max-time 4 "$health_url") == ok ]] || return 1
  [[ $(curl -sS --max-time 4 -o /dev/null -w '%{http_code}' "$protected") == 401 ]] || return 1
  local service id
  for service in api events outbox worker scheduler postgres redis nats web; do
    id=$("${compose[@]}" ps --status running -q "$service") || return 1
    [[ -n $id ]] || return 1
  done
}

database_revision() {
  "${compose[@]}" exec -T postgres psql -U downloader -d downloader -Atc \
    'SELECT version_num FROM alembic_version' 2>/dev/null
}

show_ready() {
  printf '\nPapilio Downloader v%s is ready at %s.\n' "$version" "${health_url%/healthz}"
  printf 'Configuration: %s/config/config.yml\nHealth: %s\nLog: %s/install.log\n' "$directory" "$health_url" "$directory"
  printf 'From %s, create the first administrator with:\n' "$directory"
  printf '  docker compose --env-file .env --env-file release.env exec api papilio-downloader users owner\n'
  printf 'Logs: docker compose --env-file .env --env-file release.env logs -f\n'
  printf 'Use a public HTTPS reverse proxy for Telegram webhooks and Mini App access.\n'
}

while (( $# )); do
  case $1 in
    --help|-h) usage; exit 0 ;;
    --yes|-y) yes=true; shift ;;
    --compose) registry=true; shift ;;
    --archive|--directory|--port|--health-url)
      (( $# >= 2 )) && [[ -n $2 && $2 != --* ]] || fail "Missing value for $1"
      case $1 in
        --archive) archive=$2 ;;
        --directory) directory=$2 ;;
        --port) port=$2 ;;
        --health-url) health_url=$2 ;;
      esac
      shift 2 ;;
    *) fail "Unknown option: $1" ;;
  esac
done

[[ $(uname -s):$(uname -m) == Linux:x86_64 ]] || fail 'Linux amd64 is required'
[[ $directory = /* && $directory != *$'\n'* ]] || fail 'Use an absolute installation directory'
[[ $port =~ ^[1-9][0-9]{0,4}$ ]] && (( port <= 65535 )) || fail 'Invalid loopback port'
[[ -z $health_url || $health_url =~ ^https?://[^[:space:]]+/healthz$ ]] || fail 'The health URL must end in /healthz'
for tool in curl openssl tar sha256sum flock; do
  command -v "$tool" >/dev/null || fail "Install the $tool command first"
done

network_setup=true
if [[ -n $archive ]]; then
  ! $registry || fail 'Use --compose or --archive, not both'
  [[ ${archive##*/} =~ ^papilio-downloader-([0-9]+\.[0-9]+\.[0-9]+)-linux-amd64(-compose)?\.tar\.gz$ ]] ||
    fail 'Use a versioned Downloader archive'
  version=${BASH_REMATCH[1]}
  if [[ -n ${BASH_REMATCH[2]} ]]; then registry=true; else network_setup=false; fi
else
  [[ $release =~ ^v[0-9]+\.[0-9]+\.[0-9]+$ ]] || fail 'Use the versioned release installer or supply --archive'
  version=${release#v}
fi

if ! $yes; then
  [[ -t 0 ]] || fail 'Pass --yes for a non-interactive installation'
  read -r -p "Install Papilio Downloader in $directory? [y/N] " confirm
  [[ $confirm == [yY] || $confirm == [yY][eE][sS] ]] || exit 0
fi

umask 077
scratch=$(mktemp -d)
locked=false
cleanup() {
  local status=$?
  printf 'Exit status: %s\n' "$status"
  rm -rf -- "$scratch"
  if $locked; then flock -u 9; fi
}
trap cleanup EXIT

directory=$(realpath -m -- "$directory")
[[ $directory != / ]] || fail 'Use a dedicated installation directory'
if [[ ! -e $directory ]]; then
  install -d -m 0700 -- "$directory"
elif [[ ! -d $directory || ! -O $directory ]]; then
  fail 'Use an installation directory owned by the invoking account'
elif [[ ! -f $directory/.install.lock && -n $(ls -A -- "$directory") ]]; then
  fail 'Use an empty directory or one managed by this installer'
fi
for path in .install.lock install.log .env release.env compose.yml compose.override.yml config config/config.yml current; do
  [[ ! -L $directory/$path ]] || fail "Unexpected symbolic link: $directory/$path"
done
exec 9>"$directory/.install.lock"
flock -n 9 || fail 'Another install is using this directory'
locked=true
install -m 0600 /dev/null "$directory/install.log"
exec > >(tee -a "$directory/install.log") 2>&1

compose=("${docker[@]}" compose --project-directory "$directory" --env-file .env --env-file release.env -f compose.yml)
if [[ -n $archive && $archive != /* ]]; then archive=$PWD/$archive; fi
cd -- "$directory"
if [[ -f compose.override.yml ]]; then compose+=(-f compose.override.yml); fi
unset COMPOSE_PROJECT_NAME DOWNLOADER_PORT POSTGRES_PASSWORD DOWNLOADER_IMAGE DOWNLOADER_WEB_IMAGE DOWNLOADER_POSTGRES_IMAGE
if [[ -s .env ]]; then port=$(sed -n 's/^DOWNLOADER_PORT=//p' .env); fi
[[ $port =~ ^[1-9][0-9]{0,4}$ ]] && (( port <= 65535 )) || fail 'Invalid DOWNLOADER_PORT in .env'
health_url=${health_url:-http://127.0.0.1:$port/healthz}
previous=$(cat current 2>/dev/null || :)
if [[ -n $previous ]]; then
  [[ $previous =~ ^[0-9]+\.[0-9]+\.[0-9]+$ && -s compose.yml && -s release.env && -s .env ]] ||
    fail 'Existing deployment metadata is incomplete'
  [[ $(printf '%s\n%s\n' "$previous" "$version" | sort -V | tail -n 1) == "$version" ]] ||
    fail 'Downgrade is unsupported. Restore the previous backup instead'
fi
if [[ -z $archive && $previous == "$version" ]] && ready; then
  printf 'This version is already running. No download needed.\n'
  show_ready
  exit 0
fi

if [[ -z $archive ]]; then
  file="papilio-downloader-$version-linux-amd64"
  if $registry; then file+=-compose; fi
  file+=.tar.gz
  archive=$scratch/$file
  base="https://github.com/$repository/releases/download/v$version/$file"
  printf 'Downloading %s…\n' "$file"
  fetch "$base.sha256" "$archive.sha256"
  fetch "$base" "$archive"
fi

verify "$archive"
for member in compose.yml config.example.yml release.env prepare.sh VERSION; do
  tar -xOzf "$archive" --occurrence=1 "papilio-downloader/$member" > "$scratch/$member"
  [[ -s $scratch/$member ]] || fail "Missing $member in the release"
done
[[ $(< "$scratch/VERSION") == "$version" ]] || fail 'Archive version does not match its name'
printf 'Verified v%s archive.\n' "$version"
ensure_docker
bash "$scratch/prepare.sh" "$scratch/config.example.yml" "$port" "$version"

if $registry; then
  candidate=("${docker[@]}" compose --project-directory "$directory" --env-file .env
    --env-file "$scratch/release.env" -f "$scratch/compose.yml")
  printf 'Pulling the release images…\n'
  "${candidate[@]}" pull --policy missing
else
  printf 'Loading images from the full archive…\n'
  tar -xOzf "$archive" --occurrence=1 papilio-downloader/images.tar | "${docker[@]}" load
fi

services=(web api outbox events worker scheduler)
schema=
if [[ -n $previous ]]; then
  cp -- compose.yml "$scratch/previous.yml"
  cp -- release.env "$scratch/previous.env"
  if [[ $previous != "$version" ]]; then
    schema=$(database_revision || :)
    [[ -n $schema ]] || fail 'Cannot verify the existing database revision. Start its PostgreSQL service before upgrading'
    "${compose[@]}" stop "${services[@]}"
  fi
fi
install -m 0600 "$scratch/release.env" release.env
install -m 0644 "$scratch/compose.yml" compose.yml

printf 'Starting services and checking readiness…\n'
if ! "${compose[@]}" up -d --pull never --wait --wait-timeout 160 || ! ready; then
  "${compose[@]}" logs --tail 15 migrate api web || true
  if [[ -n $previous && $previous != "$version" ]]; then
    if [[ $(database_revision || :) == "$schema" ]]; then
      printf 'Restoring the previous Compose deployment. The database revision is unchanged.\n'
      install -m 0600 "$scratch/previous.env" release.env
      install -m 0644 "$scratch/previous.yml" compose.yml
      "${compose[@]}" up -d --pull never --wait --wait-timeout 120 || true
    else
      "${compose[@]}" stop "${services[@]}" || true
      fail 'Database revision changed or is unavailable. Restore your backup or repair the new deployment before restarting'
    fi
  fi
  fail 'The installation did not become healthy. Check install.log'
fi

printf '%s\n' "$version" > current
show_ready
