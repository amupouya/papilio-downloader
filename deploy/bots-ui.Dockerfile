# Use only after verifying that backend, dependencies and assets match the
# pinned parent release and that no gateway Python files were deleted.
ARG PD_BASE_IMAGE
FROM ${PD_BASE_IMAGE}
ARG PD_RELEASE
LABEL org.opencontainers.image.revision=$PD_RELEASE
USER root
# Overlay committed gateway Python files; retain the verified parent assets.
COPY bots/downloader_bot /opt/venv/lib/python3.13/site-packages/downloader_bot
USER downloader
