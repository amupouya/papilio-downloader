#!/usr/bin/env bash
set -euo pipefail

# Prepare a Compose directory without starting Docker or changing existing settings.
template=${1:-config.example.yml}
port=${2:-8080}
version=${3:-$(< VERSION)}
[[ $port =~ ^[1-9][0-9]{0,4}$ ]] && (( port <= 65535 ))
[[ $version =~ ^[0-9]+\.[0-9]+\.[0-9]+$ ]]
umask 077
if [[ -e .env || -e config/config.yml ]]; then
  if [[ ! -s .env || ! -s config/config.yml ]]; then
    printf 'Incomplete configuration. Restore .env and config/config.yml before continuing.\n' >&2
    exit 1
  fi
  exit 0
fi

install -d -m 0700 config
db_password=$(openssl rand -hex 32)
encryption_key=$(openssl rand -hex 32)
password_salt=$(openssl rand -hex 32)
jwt_secret=$(openssl rand -hex 32)
api_secret=$(openssl rand -hex 32)
project=$(pwd -P | tr -d '\n' | sha256sum)
config=$(< "$template")
config=${config//@VERSION@/$version}
config=${config//@DB_PASSWORD@/$db_password}
config=${config//@ENCRYPTION_KEY@/$encryption_key}
config=${config//@PASSWORD_SALT@/$password_salt}
config=${config//@JWT_SECRET@/$jwt_secret}
config=${config//@API_SECRET@/$api_secret}
printf '%s\n' "$config" > config/config.yml
# Docker's unprivileged app user reads this bind mount. The parent is private.
chmod 0644 config/config.yml
printf 'COMPOSE_PROJECT_NAME=papilio-downloader-%s\nDOWNLOADER_PORT=%s\nPOSTGRES_PASSWORD=%s\n' \
  "${project:0:12}" "$port" "$db_password" > .env
