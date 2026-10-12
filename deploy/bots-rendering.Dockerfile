# Parent must match all previous pinned dependencies; adds only Pillow 12.3.0.
# Context contains committed runtime source only.
ARG PD_BASE_IMAGE
FROM ${PD_BASE_IMAGE}
ARG PD_RELEASE
LABEL org.opencontainers.image.revision=$PD_RELEASE
USER root
RUN apt-get update && apt-get install -y --no-install-recommends libfribidi0=1.0.16-1 && rm -rf /var/lib/apt/lists/*
RUN /opt/venv/bin/pip install --no-cache-dir --no-deps pillow==12.3.0
RUN /opt/venv/bin/python -c "from PIL import features; assert features.check_feature('raqm'), 'Persian shaping unavailable'"
RUN rm -rf /opt/venv/lib/python3.13/site-packages/downloader_bot /opt/venv/lib/python3.13/site-packages/downloader_contracts
COPY bots/downloader_bot /opt/venv/lib/python3.13/site-packages/downloader_bot
COPY packages/contracts/downloader_contracts /opt/venv/lib/python3.13/site-packages/downloader_contracts
USER downloader
