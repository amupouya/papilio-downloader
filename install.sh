#!/usr/bin/env bash
set -euo pipefail

release='v1.0.0'
repository='amupouya/papilio-downloader'
directory=/opt/papilio-downloader
port=8080
archive=
yes=false

usage() {
  cat <<'HELP'
Install Papilio Downloader for Linux amd64.
Usage: bash install.sh [--yes] [--directory PATH] [--port PORT] [--archive FILE]

  --yes              Install without a confirmation prompt
  --directory PATH   Persistent install directory (default /opt/papilio-downloader)
  --port PORT        Loopback port on a new installation (default 8080)
  --archive FILE     Use a local release archive with its adjacent .sha256 file
HELP
}

fail() { printf 'Error: %s\n' "$*" >&2; exit 1; }

while (( $# )); do
  case $1 in
    --help|-h) usage; exit 0 ;;
    --yes|-y) yes=true; shift ;;
    --archive|--directory|--port)
      (( $# >= 2 )) && [[ -n $2 && $2 != --* ]] || fail "Missing value for $1"
      case $1 in
        --archive) archive=$2 ;;
        --directory) directory=$2 ;;
        --port) port=$2 ;;
      esac
      shift 2 ;;
    *) fail "Unknown option: $1" ;;
  esac
done

[[ $(uname -s):$(uname -m) == Linux:x86_64 ]] || fail 'Linux amd64 is required'
[[ $directory = /* && $directory != *$'\n'* ]] || fail 'Use an absolute installation directory'
[[ $port =~ ^[1-9][0-9]{0,4}$ ]] && (( port <= 65535 )) || fail 'Invalid loopback port'
for tool in curl openssl tar sha256sum flock; do
  command -v "$tool" >/dev/null || fail "Install the $tool command first"
done

if ! $yes; then
  [[ -t 0 ]] || fail 'Pass --yes for a non-interactive installation'
  read -r -p "Install Papilio Downloader in $directory? [y/N] " confirm
  [[ $confirm == [yY] || $confirm == [yY][eE][sS] ]] || exit 0
fi

umask 077
scratch=$(mktemp -d)
trap 'rm -rf -- "$scratch"' EXIT
if [[ -z $archive ]]; then
  file="papilio-downloader-${release#v}-linux-amd64.tar.gz"
  archive=$scratch/$file
  base="https://github.com/$repository/releases/download/$release/$file"
  curl --fail --silent --show-error --location --retry 3 -o "$archive.sha256" "$base.sha256"
  curl --fail --show-error --location --retry 3 -o "$archive" "$base"
fi

file=${archive##*/}
[[ $file =~ ^papilio-downloader-([0-9]+\.[0-9]+\.[0-9]+)-linux-amd64\.tar\.gz$ ]] ||
  fail 'Use a versioned Papilio Downloader release archive'
version=${BASH_REMATCH[1]}
[[ -r $archive && -r $archive.sha256 ]] || fail 'The archive and its adjacent checksum are required'
read -r digest name < "$archive.sha256"
[[ $digest =~ ^[a-f0-9]{64}$ && $name == "$file" ]] || fail 'Invalid release checksum file'
actual=$(sha256sum -- "$archive")
[[ ${actual%% *} == "$digest" ]] || fail 'Release archive SHA-256 mismatch'

for member in compose.yml config.example.yml release.env; do
  tar -xOzf "$archive" --occurrence=1 "papilio-downloader/$member" > "$scratch/$member"
  [[ -s $scratch/$member ]] || fail "Missing $member in the release"
done

install_docker() {
  [[ $EUID == 0 ]] || fail 'Install Docker Engine and Compose or rerun with sudo'
  [[ -z $local_archive ]] || fail 'Offline installation requires Docker Engine and Compose'
  # shellcheck source=/dev/null
  . /etc/os-release
  case ${ID:-} in ubuntu|debian) ;; *) fail 'Install Docker Engine and Compose for this distribution' ;; esac
  local suite=${UBUNTU_CODENAME:-${VERSION_CODENAME:-}}
  [[ $suite =~ ^[a-z][a-z0-9-]+$ ]] || fail 'A supported Docker apt suite is required'
  install -d -m 0755 /etc/apt/keyrings
  curl -fsSL --retry 3 "https://download.docker.com/linux/$ID/gpg" -o /etc/apt/keyrings/docker.asc
  chmod 0644 /etc/apt/keyrings/docker.asc
  printf 'deb [arch=amd64 signed-by=/etc/apt/keyrings/docker.asc] https://download.docker.com/linux/%s %s stable\n' \
    "$ID" "$suite" > /etc/apt/sources.list.d/papilio-docker.list
  chmod 0644 /etc/apt/sources.list.d/papilio-docker.list
  apt-get update
  DEBIAN_FRONTEND=noninteractive apt-get install -y docker-ce docker-ce-cli containerd.io docker-compose-plugin
  systemctl enable --now docker
}

if ! command -v docker >/dev/null; then
  local_archive=
  [[ $archive == "$scratch/"* ]] || local_archive=1
  install_docker
fi
docker info --format '{{.ServerVersion}}' >/dev/null || fail 'Cannot reach the local Docker daemon'
docker compose up --help | grep -F -- '--wait' >/dev/null || fail 'Install the Docker Compose plugin with --wait support'

# Private parent directories protect the config on-host. The read-only file
# itself must be readable by the unprivileged UID in the app containers.
directory=$(realpath -m -- "$directory")
[[ $directory != / ]] || fail 'Use a dedicated installation directory'
if [[ ! -e $directory ]]; then
  install -d -m 0700 -- "$directory"
elif [[ ! -d $directory ]]; then
  fail 'The install destination is not a directory'
elif [[ ! -f $directory/.install.lock ]] && [[ -n $(ls -A -- "$directory") ]]; then
  fail 'Use an empty directory or one managed by this installer'
fi
install -d -m 0700 -- "$directory/config"
exec 9>"$directory/.install.lock"
flock -n 9 || fail 'Another install is using this directory'
install -m 0600 /dev/null "$directory/install.log"
exec > >(tee -a "$directory/install.log") 2>&1

if [[ -e $directory/.env || -e $directory/config/config.yml ]]; then
  [[ -s $directory/.env && -s $directory/config/config.yml ]] ||
    fail 'Incomplete existing configuration. Restore both .env and config/config.yml before upgrading'
else
  db_password=$(openssl rand -hex 32)
  project_hash=$(printf '%s' "$directory" | sha256sum)
  printf 'COMPOSE_PROJECT_NAME=papilio-downloader-%s\nDOWNLOADER_PORT=%s\nPOSTGRES_PASSWORD=%s\n' \
    "${project_hash:0:12}" "$port" "$db_password" > "$scratch/deployment.env"
  encryption_key=$(openssl rand -hex 32)
  password_salt=$(openssl rand -hex 32)
  jwt_secret=$(openssl rand -hex 32)
  api_secret=$(openssl rand -hex 32)
  config=$(< "$scratch/config.example.yml")
  config=${config//@VERSION@/$version}
  config=${config//@DB_PASSWORD@/$db_password}
  config=${config//@ENCRYPTION_KEY@/$encryption_key}
  config=${config//@PASSWORD_SALT@/$password_salt}
  config=${config//@JWT_SECRET@/$jwt_secret}
  config=${config//@API_SECRET@/$api_secret}
  printf '%s\n' "$config" > "$scratch/config.yml"
  unset db_password encryption_key password_salt jwt_secret api_secret config
  install -m 0600 "$scratch/deployment.env" "$directory/.env"
  install -m 0644 "$scratch/config.yml" "$directory/config/config.yml"
fi

cd -- "$directory"
port=$(sed -n 's/^DOWNLOADER_PORT=//p' .env)
[[ $port =~ ^[1-9][0-9]{0,4}$ ]] && (( port <= 65535 )) || fail 'Invalid DOWNLOADER_PORT in .env'
unset COMPOSE_PROJECT_NAME DOWNLOADER_PORT POSTGRES_PASSWORD DOWNLOADER_IMAGE DOWNLOADER_WEB_IMAGE DOWNLOADER_POSTGRES_IMAGE
compose=(docker compose --env-file .env --env-file release.env -f compose.yml)
if [[ -f compose.override.yml ]]; then compose+=(-f compose.override.yml); fi

printf 'Loading the verified v%s images…\n' "$version"
tar -xOzf "$archive" papilio-downloader/images.tar | docker load

# Stop existing application processes before applying migrations with the new image.
if [[ -s compose.yml && -s release.env ]] && [[ $(cat current 2>/dev/null || :) != "$version" ]]; then
  "${compose[@]}" stop web api outbox events worker scheduler
fi
install -m 0600 "$scratch/release.env" release.env
install -m 0644 "$scratch/compose.yml" compose.yml
"${compose[@]}" up -d --pull never --wait --wait-timeout 90 postgres redis nats
"${compose[@]}" run --rm --no-deps --pull never migrate
"${compose[@]}" up -d --pull never --wait --wait-timeout 120
curl -fsS --max-time 5 "http://127.0.0.1:$port/healthz" >/dev/null
printf '%s\n' "$version" > current

printf '\nPapilio Downloader v%s is ready at http://127.0.0.1:%s.\n' "$version" "$port"
printf 'Create the first administrator from %s:\n' "$directory"
printf '  docker compose --env-file .env --env-file release.env exec api papilio-downloader users owner\n'
printf 'Use a public HTTPS reverse proxy for Telegram webhooks and Mini App access.\n'
