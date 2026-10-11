FROM python:3.13-slim@sha256:bf44cdfcb76cd3b41e879bc058fc37ec5872002ccfde7fcb765e218cde0cd79c AS build
WORKDIR /build
ENV PIP_DISABLE_PIP_VERSION_CHECK=1
COPY api/requirements.lock requirements.lock
RUN python -m venv /opt/venv
ENV PATH="/opt/venv/bin:$PATH"
RUN pip install --no-cache-dir -r requirements.lock
COPY packages/contracts packages/contracts
COPY api api
RUN pip install --no-cache-dir --no-deps ./packages/contracts ./api && pip check

FROM python:3.13-slim@sha256:bf44cdfcb76cd3b41e879bc058fc37ec5872002ccfde7fcb765e218cde0cd79c
ARG PD_RELEASE=development
LABEL org.opencontainers.image.revision=$PD_RELEASE
ENV PATH="/opt/venv/bin:$PATH" PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1 PAPILIO_CONFIG=/app/config.yml.sample
WORKDIR /app
RUN apt-get update && apt-get install -y --no-install-recommends ffmpeg=7:7.1.5-0+deb13u1 && rm -rf /var/lib/apt/lists/*
RUN useradd --uid 10001 --create-home downloader && install -d -o 10001 -g 10001 /artifacts
COPY --from=build /opt/venv /opt/venv
COPY api/alembic.ini api/alembic.ini
COPY api/migrations api/migrations
COPY config.yml.sample config.yml.sample
USER downloader
CMD ["uvicorn", "src.apps.api:app", "--host", "0.0.0.0", "--port", "8000", "--no-access-log"]
