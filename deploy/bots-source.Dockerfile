# Use only with a verified parent release whose dependency manifests match.
# Build context must be an archive of committed runtime source.
ARG PD_BASE_IMAGE
FROM ${PD_BASE_IMAGE}
ARG PD_RELEASE
LABEL org.opencontainers.image.revision=$PD_RELEASE
USER root
RUN rm -rf /opt/venv/lib/python3.13/site-packages/downloader_bot /opt/venv/lib/python3.13/site-packages/downloader_contracts
COPY bots/downloader_bot /opt/venv/lib/python3.13/site-packages/downloader_bot
COPY packages/contracts/downloader_contracts /opt/venv/lib/python3.13/site-packages/downloader_contracts
USER downloader
