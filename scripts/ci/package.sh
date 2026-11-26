#!/usr/bin/env bash
set -euo pipefail

cd "$(git rev-parse --show-toplevel)"
out=${1:-dist}
mkdir -p "$out"
out=$(cd "$out" && pwd)
repo=${GITHUB_REPOSITORY:-stupidprogrammer4/papilio-downloader}
repo=${repo,,}
[[ "$repo" =~ ^[a-z0-9._-]+/[a-z0-9._-]+$ ]]
revision=$(git rev-parse HEAD)
version=$(python3 -c 'import tomllib; print(tomllib.load(open("pyproject.toml", "rb"))["project"]["version"])')
[[ "$version" =~ ^[0-9]+\.[0-9]+\.[0-9]+$ ]]
package="papilio-downloader-$version-linux-amd64"
image="ghcr.io/$repo:$version"
postgres="ghcr.io/$repo:$version-postgres"
work=$(mktemp -d)
container=
cleanup() {
  if [[ -n "$container" ]]; then docker rm "$container" >/dev/null 2>&1 || true; fi
  rm -rf -- "$work"
}
trap cleanup EXIT

labels=(
  --label "org.opencontainers.image.source=https://github.com/$repo"
  --label "org.opencontainers.image.revision=$revision"
  --label "org.opencontainers.image.version=$version"
)
build_args=(--platform linux/amd64 --progress plain --build-arg DEBIAN_MIRROR)
docker build "${build_args[@]}" -f deploy/Dockerfile \
  "${labels[@]}" --label org.opencontainers.image.licenses=GPL-3.0-only -t "$image" .
docker build "${build_args[@]}" -f deploy/Dockerfile.postgres \
  "${labels[@]}" -t "$postgres" .
for dependency in nats:2.12-alpine redis:8-bookworm; do
  docker image inspect "$dependency" >/dev/null 2>&1 || docker pull --platform linux/amd64 "$dependency"
done

bundle="$work/papilio-downloader"
mkdir -p "$bundle" "$work/wheel"
cp deploy/{compose.yml,config.example.yml} LICENSE "$bundle"
printf '%s\n' "$version" > "$bundle/version"
printf 'DOWNLOADER_IMAGE=%s\nDOWNLOADER_POSTGRES_IMAGE=%s\n' \
  "$image" "$postgres" > "$bundle/release.env"
sed -e "s|^release_version='' |release_version='$version' |" \
  -e "s|^release_repository='[^']*' |release_repository='$repo' |" \
  scripts/install/install.sh > "$out/$package-install.sh"
chmod 0755 "$out/$package-install.sh"
cp "$out/$package-install.sh" "$bundle/install.sh"
container=$(docker create "$image")
docker cp "$container:/wheels/." "$work/wheel/"
wheels=("$work"/wheel/*.whl)
[[ ${#wheels[@]} == 1 && -f "${wheels[0]}" ]]
wheel=${wheels[0]##*/}
[[ "$wheel" == "papilio_downloader-$version-cp313-cp313-linux_x86_64.whl" ]]
cp "${wheels[0]}" "$out/$wheel"

tar -czf "$out/$package-compose.tar.gz" -C "$work" papilio-downloader
docker image save "$image" "$postgres" nats:2.12-alpine redis:8-bookworm \
  | gzip -1 > "$bundle/images.tar.gz"
tar -czf "$out/$package.tar.gz" -C "$work" papilio-downloader
(
  cd "$out"
  for artifact in "$package.tar.gz" "$package-compose.tar.gz" "$package-install.sh" "$wheel"; do
    sha256sum "$artifact" > "$artifact.sha256"
    sha256sum -c "$artifact.sha256"
  done
)
bash scripts/ci/installer-smoke.sh "$out/$package-install.sh" "$out/$package.tar.gz"

if [[ -n ${GITHUB_OUTPUT:-} ]]; then
  printf 'name=%s\nwheel=%s\n' "$package" "$wheel" >> "$GITHUB_OUTPUT"
fi
