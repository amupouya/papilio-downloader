FROM python:3.13-slim@sha256:bf44cdfcb76cd3b41e879bc058fc37ec5872002ccfde7fcb765e218cde0cd79c
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1
RUN apt-get update && apt-get install -y --no-install-recommends \
    ca-certificates curl iproute2 nftables dbus libdbus-1-3 libpcap0.8t64 \
    libtss2-esys-3.0.2-0t64 libtss2-tctildr0t64 libnss3-tools libcap2-bin gnupg2 \
    && curl --fail --silent --show-error --location --proto '=https' \
      --max-time 180 --retry 2 \
      https://pkg.cloudflareclient.com/pool/bookworm/main/c/cloudflare-warp/cloudflare-warp_2026.8.2115.0_amd64.deb \
      -o /tmp/warp.deb \
    && echo '9667fccceb7b9b80c18cfeafb0a0f183b3070424c8d9f8a1cfba35311aa155c1  /tmp/warp.deb' | sha256sum -c - \
    && mkdir /opt/warp \
    && dpkg-deb -x /tmp/warp.deb /opt/warp \
    && ln -s /opt/warp/bin/warp-cli /usr/local/bin/warp-cli \
    && rm -rf /tmp/warp.deb /var/lib/apt/lists/* \
    && rm -f /etc/machine-id \
    && ln -s /run/machine-id /etc/machine-id
COPY deploy/warp /opt/pd-warp
ARG PD_RELEASE=development
LABEL org.opencontainers.image.revision=$PD_RELEASE
CMD ["python", "/opt/pd-warp/supervisor.py"]
