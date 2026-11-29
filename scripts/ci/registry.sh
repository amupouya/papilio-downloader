#!/usr/bin/env bash
set -euo pipefail

version=${1:?Usage: registry.sh VERSION}
registry=${PAPILIO_REGISTRY:?Set the target registry repository}
[[ $version =~ ^[0-9]+\.[0-9]+\.[0-9]+$ ]]
revision=$(git rev-parse HEAD)
push_log=$(mktemp)
trap 'unlink "$push_log"' EXIT
for suffix in '' -web -postgres; do
  local_image="papilio-downloader$suffix:$version"
  registry_image="$registry:$version$suffix"
  identity=$(docker image inspect "$local_image" --format \
    '{{.Os}}/{{.Architecture}} {{index .Config.Labels "org.opencontainers.image.version"}} {{index .Config.Labels "org.opencontainers.image.revision"}}')
  [[ $identity == "linux/amd64 $version $revision" ]]
  docker tag "$local_image" "$registry_image"
  docker push --platform linux/amd64 "$registry_image" | tee "$push_log"
  expected=$(awk '$2 == "digest:" {print $3}' "$push_log")
  [[ $expected =~ ^sha256:[a-f0-9]{64}$ ]]
  if [[ $registry == 127.0.0.1:*/* ]]; then
    observed=$(curl -fsSI --max-time 10 \
      -H 'Accept: application/vnd.oci.image.manifest.v1+json, application/vnd.docker.distribution.manifest.v2+json' \
      "http://${registry%%/*}/v2/${registry#*/}/manifests/$version$suffix" |
      awk 'tolower($1) == "docker-content-digest:" {sub(/\r$/, "", $2); print $2}')
  else
    observed=$(docker buildx imagetools inspect --format '{{json .Manifest.Digest}}' "$registry_image" | jq -er .)
  fi
  [[ $observed == "$expected" ]]
  printf 'Registry verified %s at %s\n' "$registry_image" "$observed"
done
