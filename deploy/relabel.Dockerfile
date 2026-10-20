# Use only when every runtime file and dependency manifest for this process
# is byte-identical to the verified parent release.
ARG PD_BASE_IMAGE
FROM ${PD_BASE_IMAGE}
ARG PD_RELEASE
LABEL org.opencontainers.image.revision=$PD_RELEASE
