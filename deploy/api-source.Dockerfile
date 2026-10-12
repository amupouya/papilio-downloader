# Use only with a verified parent release whose dependency manifests match.
# Build context must be an archive of committed runtime source.
ARG PD_BASE_IMAGE
FROM ${PD_BASE_IMAGE}
ARG PD_RELEASE
LABEL org.opencontainers.image.revision=$PD_RELEASE
USER root
RUN rm -rf /opt/venv/lib/python3.13/site-packages/src /opt/venv/lib/python3.13/site-packages/downloader_contracts /app/api/migrations
COPY api/src /opt/venv/lib/python3.13/site-packages/src
COPY packages/contracts/downloader_contracts /opt/venv/lib/python3.13/site-packages/downloader_contracts
COPY api/migrations /app/api/migrations
COPY api/alembic.ini /app/api/alembic.ini
COPY config.yml.sample /app/config.yml.sample
USER downloader
