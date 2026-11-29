ARG PYTHON_IMAGE=python:3.13-slim-bookworm
ARG NODE_IMAGE=node:22-bookworm-slim
ARG CADDY_IMAGE=caddy:2-alpine
ARG DEBIAN_MIRROR=deb.debian.org

FROM ${PYTHON_IMAGE} AS build
ARG DEBIAN_MIRROR
RUN sed -i "s|http://deb.debian.org|https://${DEBIAN_MIRROR}|g" /etc/apt/sources.list.d/debian.sources \
    && apt-get -o Acquire::https::Timeout=20 update && apt-get install -y --no-install-recommends \
    ca-certificates curl gcc libc6-dev unzip \
    && rm -rf /var/lib/apt/lists/*
WORKDIR /build
COPY backend/ ./
RUN python -m pip wheel --wheel-dir /wheels '.[tasks]' \
    && python -m venv /opt/downloader \
    && /opt/downloader/bin/pip install --no-index --no-deps /wheels/*.whl \
    && /opt/downloader/bin/pip check
RUN curl -fsSL --retry 3 -o /tmp/deno.zip \
    https://dl.deno.land/release/v2.9.8/deno-x86_64-unknown-linux-gnu.zip \
    && echo 'a39762429792913fe762ef0b59c9cba41dbd38195984da99221a193b13d97b40  /tmp/deno.zip' | sha256sum -c \
    && unzip -q /tmp/deno.zip -d /usr/local/bin

FROM ${PYTHON_IMAGE} AS runtime
ARG DEBIAN_MIRROR
RUN sed -i "s|http://deb.debian.org|https://${DEBIAN_MIRROR}|g" /etc/apt/sources.list.d/debian.sources \
    && apt-get -o Acquire::https::Timeout=20 update && apt-get install -y --no-install-recommends ca-certificates ffmpeg \
    && rm -rf /var/lib/apt/lists/* \
    && install -d -o 10001 -g 10001 /var/lib/downloader /var/lib/downloader/files /var/lib/downloader/tmp
COPY --from=build /opt/downloader /opt/downloader
COPY --from=build /usr/local/bin/deno /usr/local/bin/deno
COPY deploy/initialize.py deploy/healthcheck.py /opt/downloader/
ENV PATH="/opt/downloader/bin:${PATH}" \
    HOME=/var/lib/downloader \
    PAPILIO_CONFIG=/etc/downloader/config.yml \
    PYTHONUNBUFFERED=1
USER 10001:10001
WORKDIR /opt/downloader/share/papilio-downloader

FROM ${NODE_IMAGE} AS frontend
WORKDIR /build
RUN npm install --global pnpm@9.15.9
COPY frontend/admin/package.json frontend/admin/pnpm-lock.yaml ./admin/
COPY frontend/miniapp/package.json frontend/miniapp/pnpm-lock.yaml ./miniapp/
RUN pnpm --dir admin install --frozen-lockfile \
    && pnpm --dir miniapp install --frozen-lockfile
COPY frontend/admin/ ./admin/
COPY frontend/miniapp/ ./miniapp/
RUN pnpm --dir admin build && pnpm --dir miniapp build

FROM ${CADDY_IMAGE} AS web
COPY deploy/Caddyfile /etc/caddy/Caddyfile
COPY --from=frontend /build/admin/dist/ /srv/
COPY --from=frontend /build/miniapp/dist/ /srv/mini-app/


FROM scratch AS native
COPY --from=build /wheels/ /wheels/
COPY --from=build /usr/local/bin/deno /bin/deno
COPY --from=web /usr/bin/caddy /bin/caddy
COPY --from=web /srv/ /ui/
COPY deploy/Caddyfile deploy/initialize.py /share/
