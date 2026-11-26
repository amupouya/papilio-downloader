ARG PYTHON_IMAGE=python:3.13-slim@sha256:8d9d0b8bcf6506481eae4907c18f5e3e7902e629f5f6d684f9e7c32e85e3ddf0
ARG DEBIAN_MIRROR=deb.debian.org
FROM ${PYTHON_IMAGE} AS build

ARG DEBIAN_MIRROR
WORKDIR /build
RUN sed -i "s|http://deb.debian.org|https://${DEBIAN_MIRROR}|g" /etc/apt/sources.list.d/debian.sources \
    && apt-get -o Acquire::https::Timeout=30 update \
    && apt-get install -y --no-install-recommends gcc libc6-dev curl unzip \
    && rm -rf /var/lib/apt/lists/*
COPY pyproject.toml README.md LICENSE MANIFEST.in setup.py alembic.ini config.yml.sample ./
COPY migrations ./migrations
COPY src ./src
RUN python -m pip wheel --no-deps --no-cache-dir --wheel-dir /wheels . \
    && python -m venv /opt/venv \
    && set -- /wheels/*.whl \
    && /opt/venv/bin/pip install --no-cache-dir "$1[tasks]" \
    && /opt/venv/bin/pip check
RUN curl -fsSL --retry 3 --output /tmp/deno.zip \
        https://dl.deno.land/release/v2.9.8/deno-x86_64-unknown-linux-gnu.zip \
    && echo 'a39762429792913fe762ef0b59c9cba41dbd38195984da99221a193b13d97b40  /tmp/deno.zip' | sha256sum -c \
    && unzip -q /tmp/deno.zip -d /usr/local/bin \
    && rm /tmp/deno.zip

FROM ${PYTHON_IMAGE}
ARG DEBIAN_MIRROR
WORKDIR /app
ENV PATH="/opt/venv/bin:$PATH" PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 HOME=/var/lib/downloader
RUN sed -i "s|http://deb.debian.org|https://${DEBIAN_MIRROR}|g" /etc/apt/sources.list.d/debian.sources \
    && apt-get -o Acquire::https::Timeout=30 update \
    && apt-get install -y --no-install-recommends ffmpeg \
    && rm -rf /var/lib/apt/lists/* \
    && install -d -m 0700 -o 10001 -g 10001 /var/lib/downloader
COPY --from=build /opt/venv /opt/venv
COPY --from=build /wheels /wheels
COPY --from=build /usr/local/bin/deno /usr/local/bin/deno
COPY deploy/initialize.py ./
USER 10001:10001
EXPOSE 8080
CMD ["uvicorn", "src.entrypoints.api:app", "--host", "0.0.0.0", "--port", "8080"]
