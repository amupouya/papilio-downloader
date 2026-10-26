# Use only after verifying dependencies/assets against the pinned parent
# and ensuring no gateway or contract Python files were deleted.
ARG PD_BASE_IMAGE
FROM ${PD_BASE_IMAGE}
ARG PD_RELEASE
LABEL org.opencontainers.image.revision=$PD_RELEASE
USER root
# Overlay committed gateway Python files; retain the verified parent assets.
COPY bots/downloader_bot /opt/venv/lib/python3.13/site-packages/downloader_bot
COPY packages/contracts/downloader_contracts /opt/venv/lib/python3.13/site-packages/downloader_contracts
USER downloader
