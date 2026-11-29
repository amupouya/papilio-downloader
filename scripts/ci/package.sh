#!/usr/bin/env bash
set -euo pipefail

version=${1:?Usage: package.sh VERSION [OUTPUT_DIRECTORY]}
out=${2:-dist}
[[ $version =~ ^[0-9]+\.[0-9]+\.[0-9]+$ ]]
grep -Fx "version = \"$version\"" backend/pyproject.toml >/dev/null
grep -Fx "release='v$version'" install.sh >/dev/null
mkdir -p -- "$out"
out=$(realpath "$out")
work=$(mktemp -d)
trap 'rm -rf -- "$work"' EXIT

app=papilio-downloader:$version
web=papilio-downloader-web:$version
postgres=papilio-downloader-postgres:$version
build=(docker build --platform linux/amd64 --build-arg DEBIAN_MIRROR)
"${build[@]}" -f deploy/Dockerfile --target runtime -t "$app" .
"${build[@]}" -f deploy/Dockerfile --target web -t "$web" .
"${build[@]}" -f deploy/postgres.Dockerfile -t "$postgres" .
for image in nats:2.12-alpine redis:8-bookworm; do
  docker image inspect "$image" >/dev/null 2>&1 || docker pull --platform linux/amd64 "$image"
done

bundle=$work/papilio-downloader
mkdir "$bundle"
cp deploy/{compose.yml,config.example.yml} install.sh LICENSE "$bundle/"
printf 'DOWNLOADER_IMAGE=%s\nDOWNLOADER_WEB_IMAGE=%s\nDOWNLOADER_POSTGRES_IMAGE=%s\n' \
  "$app" "$web" "$postgres" > "$bundle/release.env"
docker save -o "$bundle/images.tar" "$app" "$web" "$postgres" nats:2.12-alpine redis:8-bookworm
name=papilio-downloader-$version-linux-amd64
tar -czf "$out/$name.tar.gz" -C "$work" papilio-downloader
cp install.sh "$out/$name-install.sh"
(cd "$out" && sha256sum "$name.tar.gz" > "$name.tar.gz.sha256" &&
  sha256sum --strict -c "$name.tar.gz.sha256")
