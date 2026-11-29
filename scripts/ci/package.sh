#!/usr/bin/env bash
set -euo pipefail

version=${1:?Usage: package.sh VERSION [OUTPUT_DIRECTORY]}
out=${2:-dist}
[[ $version =~ ^[0-9]+\.[0-9]+\.[0-9]+$ ]]
grep -Fx "version = \"$version\"" backend/pyproject.toml >/dev/null
mkdir -p -- "$out"
out=$(realpath "$out")
work=$(mktemp -d)
trap 'rm -rf -- "$work"' EXIT

repo=${GITHUB_REPOSITORY:-amupouya/papilio-downloader}
registry=${PAPILIO_REGISTRY:-ghcr.io/${repo,,}}
revision=$(git rev-parse HEAD)
app=papilio-downloader:$version
web=papilio-downloader-web:$version
postgres=papilio-downloader-postgres:$version
build=(docker build --platform linux/amd64 --build-arg DEBIAN_MIRROR --provenance=false
  --label "org.opencontainers.image.source=https://github.com/$repo"
  --label "org.opencontainers.image.revision=$revision"
  --label "org.opencontainers.image.version=$version"
  --label org.opencontainers.image.licenses=GPL-3.0-only)
"${build[@]}" -f deploy/Dockerfile --target runtime -t "$app" .
"${build[@]}" -f deploy/Dockerfile --target web -t "$web" .
"${build[@]}" -f deploy/postgres.Dockerfile -t "$postgres" .
for image in nats:2.12-alpine redis:8-bookworm; do
  docker image inspect "$image" >/dev/null 2>&1 || docker pull --platform linux/amd64 "$image"
done

bundle=$work/papilio-downloader
mkdir "$bundle"
cp deploy/{compose.yml,config.example.yml} scripts/install/prepare.sh LICENSE "$bundle/"
printf '%s\n' "$version" > "$bundle/VERSION"
name=papilio-downloader-$version-linux-amd64
sed "s/^release='' /release='v$version' /" install.sh > "$out/$name-install.sh"
chmod 0755 "$out/$name-install.sh"
cp "$out/$name-install.sh" "$bundle/install.sh"

printf 'DOWNLOADER_IMAGE=%s\nDOWNLOADER_WEB_IMAGE=%s\nDOWNLOADER_POSTGRES_IMAGE=%s\n' \
  "$registry:$version" "$registry:$version-web" "$registry:$version-postgres" > "$bundle/release.env"
members=(papilio-downloader/{VERSION,LICENSE,compose.yml,config.example.yml,release.env,prepare.sh,install.sh})
tar -czf "$out/$name-compose.tar.gz" -C "$work" "${members[@]}"

printf 'DOWNLOADER_IMAGE=%s\nDOWNLOADER_WEB_IMAGE=%s\nDOWNLOADER_POSTGRES_IMAGE=%s\n' \
  "$app" "$web" "$postgres" > "$bundle/release.env"
cp scripts/install/native.sh "$bundle/native.sh"
"${build[@]}" -f deploy/Dockerfile --target native --output "type=local,dest=$bundle/native" .
wheel="papilio_downloader-$version-cp313-cp313-linux_x86_64.whl"
cp "$bundle/native/wheels/$wheel" "$out/"
docker save -o "$bundle/images.tar" "$app" "$web" "$postgres" nats:2.12-alpine redis:8-bookworm
tar -czf "$out/$name.tar.gz" -C "$work" "${members[@]}" \
  papilio-downloader/{native.sh,native,images.tar}
(
  cd "$out"
  for asset in "$name.tar.gz" "$name-compose.tar.gz" "$name-install.sh" "$wheel"; do
    sha256sum "$asset" > "$asset.sha256"
    sha256sum --strict -c "$asset.sha256"
  done
)
