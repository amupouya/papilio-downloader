# Install Papilio Downloader

The [release page](https://github.com/amupouya/papilio-downloader/releases/latest)
provides four Linux amd64 downloads with SHA-256 checksums.

| File | Use it for |
| --- | --- |
| `*-install.sh` | Interactive or unattended server installation. |
| `*-linux-amd64.tar.gz` | Full offline installation. Includes the installer, all Docker images, Python wheels, static panel and Mini App, Deno and Caddy. |
| `*-linux-amd64-compose.tar.gz` | Small Compose bundle. Pulls the Downloader images from [GitHub Packages](https://github.com/users/amupouya/packages/container/package/papilio-downloader). |
| `*.whl` | Python backend package for an existing CPython 3.13 environment. |

## Install on a Linux server

Use the [one-line installer](../README.md#quick-start) with root or sudo. The
installer verifies the archive, starts PostgreSQL, NATS and Redis, applies
migrations, then starts the API, workers, panel and Mini App. Use `--yes` to
skip the confirmation, `--compose` to download the small registry-backed
bundle or `--archive FILE` for either local archive with its checksum.

Automatic Docker setup uses systemd and targets Ubuntu, Debian, Fedora, RHEL,
CentOS Stream, AlmaLinux, Rocky Linux, Oracle Linux, Amazon Linux, Arch and
openSUSE. On another Linux distribution, install Docker Engine and its Compose
plugin first. Offline mode requires both to be present.

The default directory is `/opt/papilio-downloader` and the panel listens on
`127.0.0.1:8080`. Use `--directory /absolute/path` or `--port 8080` on a new
installation, and `--health-url` for a custom readiness endpoint ending in
`/healthz`. Compose overrides stay in `compose.override.yml`. The installer
reuses a healthy installation of the same version without downloading it
again, and records the last run in `install.log`.

## Offline installation

Place the versioned installer, full archive and archive checksum together.

```bash
version=1.2.0
bundle="papilio-downloader-$version-linux-amd64"
sha256sum -c "$bundle-install.sh.sha256"
sudo bash "$bundle-install.sh" --archive "$bundle.tar.gz" --yes
```

## Manual Compose installation

Choose the small Compose archive when your host can pull from GHCR and Docker
Hub. Choose the full archive and load its images when it cannot. Run the
following in a new location for the installation.

```bash
version=1.2.0
bundle="papilio-downloader-$version-linux-amd64-compose.tar.gz"
# For offline Compose, use:
# bundle="papilio-downloader-$version-linux-amd64.tar.gz"
sha256sum -c "$bundle.sha256" && tar -xzf "$bundle"
cd papilio-downloader
bash prepare.sh
if [ -f images.tar ]; then
    docker load -i images.tar
    docker compose --env-file .env --env-file release.env up -d --wait --pull never
else
    docker compose --env-file .env --env-file release.env up -d --wait
fi
curl -fsS http://127.0.0.1:8080/healthz
docker compose --env-file .env --env-file release.env exec api papilio-downloader users owner
```

The helper creates private settings on first use and keeps them on later runs.
The data volumes belong to the generated Compose project. Keep both
`.env` and `config/config.yml` along with the volumes when you update it.

## Native installation without Docker

Extract the verified **full archive**. Use Linux amd64 with glibc 2.36 or
newer, CPython 3.13 with `venv`, OpenSSL and FFmpeg. Provision PostgreSQL with
`permuteseq`, NATS with JetStream and Redis separately. Installing the packaged
Python dependencies and serving the compiled panel requires no package
registry or Node.js.

```bash
cd papilio-downloader
bash native.sh setup
# Set your database, NATS and Redis addresses and credentials in config/native.yml.
bash native.sh migrate
bash native.sh owner
```

Run each command in a separate supervised process as the installation user.

```bash
bash native.sh api
bash native.sh events
bash native.sh outbox
bash native.sh worker
bash native.sh scheduler
bash native.sh web
```

The native API listens on loopback port 8081 and the web server on loopback
port 8080. When changing the API port, give both `api` and `web` the same
`PAPILIO_API_PORT`. Change the loopback web port with `PAPILIO_WEB_LISTEN=127.0.0.1:PORT`.
Use the [project README](../README.md#quick-start) for the public HTTPS proxy,
bot registration and webhook configuration.

## Upgrade

Back up PostgreSQL, the file volume and configuration. Run the new
installer against the same directory. A failed upgrade restores the
previous Compose deployment if the database revision is unchanged.
If the revision changed or cannot be verified, the installer stops the
application. Repair the new deployment or restore the backup before
restarting. The installer never automatically downgrades PostgreSQL data
or Alembic migrations.

After upgrading to 1.2.0, submit the webhook settings again for each existing
bot so Telegram sends group membership changes and channel posts. Users can
add the bot to their groups and channels from its `/start` menu. To handle
ordinary messages containing links in a group, the bot must be a group admin
or have privacy mode disabled in BotFather. Telegram requires re-adding the
bot to the group after disabling privacy mode.

Extract the new full archive into a clean directory for a native upgrade.
Stop the old processes and back up PostgreSQL. Move or point the new setup
at your existing configuration and storage, then run the new setup and
migrations there. Do not merge the versioned wheel directories.
