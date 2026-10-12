# Parent must contain exactly the same committed application source.
ARG PD_BASE_IMAGE
FROM ${PD_BASE_IMAGE}
USER root
RUN apt-get update && apt-get install -y --no-install-recommends libfribidi0=1.0.16-1 && rm -rf /var/lib/apt/lists/*
RUN /opt/venv/bin/python -c "from PIL import features; assert features.check_feature('raqm'), 'Persian shaping unavailable'"
USER downloader
ARG PD_RELEASE
LABEL org.opencontainers.image.revision=$PD_RELEASE
