# Upgrade a verified parent with the separately pinned RabbitMQ adapters.
# Build context must be an archive of committed runtime source.
ARG PD_BASE_IMAGE
FROM ${PD_BASE_IMAGE}
ARG PD_RELEASE
LABEL org.opencontainers.image.revision=$PD_RELEASE
USER root
COPY api/requirements.rabbit.lock /tmp/requirements.rabbit.lock
RUN /opt/venv/bin/pip install --no-cache-dir --no-deps -r /tmp/requirements.rabbit.lock && /opt/venv/bin/pip check && rm /tmp/requirements.rabbit.lock
RUN rm -rf /opt/venv/lib/python3.13/site-packages/src /opt/venv/lib/python3.13/site-packages/downloader_contracts /app/api/migrations
COPY api/src /opt/venv/lib/python3.13/site-packages/src
COPY packages/contracts/downloader_contracts /opt/venv/lib/python3.13/site-packages/downloader_contracts
COPY api/migrations /app/api/migrations
COPY api/alembic.ini /app/api/alembic.ini
COPY config.yml.sample /app/config.yml.sample
USER downloader
