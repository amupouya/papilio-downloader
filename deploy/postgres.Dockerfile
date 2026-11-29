ARG POSTGRES_IMAGE=postgres:17-trixie
ARG PYTHON_IMAGE=python:3.13-slim-bookworm
FROM ${PYTHON_IMAGE} AS certificates
FROM ${POSTGRES_IMAGE} AS build
ARG DEBIAN_MIRROR=deb.debian.org
COPY --from=certificates /etc/ssl/certs/ca-certificates.crt /etc/ssl/certs/ca-certificates.crt
RUN sed -i "s|http://deb.debian.org|https://${DEBIAN_MIRROR}|g" /etc/apt/sources.list.d/debian.sources \
    && rm -f /etc/apt/sources.list.d/pgdg.list \
    && apt-get -o Acquire::https::Timeout=20 update \
    && apt-get install -y --no-install-recommends build-essential ca-certificates curl unzip \
    && apt-get download postgresql-server-dev-17 \
    && dpkg-deb --extract ./postgresql-server-dev-17_*.deb / \
    && rm -rf /var/lib/apt/lists/* ./postgresql-server-dev-17_*.deb
WORKDIR /build
RUN curl -fsSL --retry 3 -o permuteseq.zip \
    https://api.pgxn.org/dist/permuteseq/1.2.2/permuteseq-1.2.2.zip \
    && echo '4ba7ee03b3a4e828c2d4826dfe4aa6ad988fc02e5f2ace09f3c2917374713d74  permuteseq.zip' | sha256sum -c \
    && unzip -q permuteseq.zip \
    && make -C permuteseq-1.2.2 PG_CONFIG=/usr/lib/postgresql/17/bin/pg_config with_llvm=no \
    && make -C permuteseq-1.2.2 PG_CONFIG=/usr/lib/postgresql/17/bin/pg_config with_llvm=no DESTDIR=/out install
FROM ${POSTGRES_IMAGE}
COPY --from=build /out/ /
