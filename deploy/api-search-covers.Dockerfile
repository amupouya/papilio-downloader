# Overlay only verified committed source changes on a pinned parent release.
# Dependencies and deleted files must be checked before using this build.
ARG PD_BASE_IMAGE
FROM ${PD_BASE_IMAGE}
ARG PD_RELEASE
LABEL org.opencontainers.image.revision=$PD_RELEASE
USER root
COPY api/src /opt/venv/lib/python3.13/site-packages/src
COPY packages/contracts/downloader_contracts /opt/venv/lib/python3.13/site-packages/downloader_contracts
USER downloader
