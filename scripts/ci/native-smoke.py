"""Run the unpacked native distribution against isolated dependencies."""

import json
import os
import secrets
import signal
import socket
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import urlopen


def docker(*args, env=None):
    return subprocess.check_output(
        ["docker", *args], text=True, env=env
    ).strip()


def port():
    with socket.socket() as listener:
        listener.bind(("127.0.0.1", 0))
        return str(listener.getsockname()[1])


def wait_for(check):
    for _ in range(90):
        try:
            if check():
                return
        except (OSError, URLError):
            pass
        time.sleep(1)
    raise RuntimeError("The native test service did not become healthy")


def main(archive):
    with tempfile.TemporaryDirectory() as directory:
        bundle = Path(directory) / "papilio-downloader"
        subprocess.run(
            [
                "tar",
                "-xzf",
                archive,
                "-C",
                directory,
                "--exclude=*/images.tar",
            ],
            check=True,
        )
        containers, processes = [], {}
        password = secrets.token_hex(24)
        env = {
            **os.environ,
            "POSTGRES_PASSWORD": password,
            "PAPILIO_CONFIG": str(bundle / "config/native.yml"),
        }

        def start(image, service_port, *args, options=()):
            ident = docker(
                "run",
                "--rm",
                "-d",
                "-p",
                f"127.0.0.1::{service_port}",
                *options,
                image,
                *args,
                env=env,
            )
            containers.append(ident)
            return ident, docker("port", ident, f"{service_port}/tcp")

        def native(*args, **kwargs):
            return subprocess.run(
                ["bash", "native.sh", *args],
                cwd=bundle,
                env=env,
                check=True,
                **kwargs,
            )

        try:
            version = (bundle / "VERSION").read_text().strip()
            postgres, db = start(
                f"papilio-downloader-postgres:{version}",
                5432,
                options=(
                    "-e",
                    "POSTGRES_USER=downloader",
                    "-e",
                    "POSTGRES_DB=downloader",
                    "-e",
                    "POSTGRES_PASSWORD",
                ),
            )
            _, redis = start("redis:8-bookworm", 6379)
            _, nats = start("nats:2.12-alpine", 4222, "-js")
            wait_for(
                lambda: (
                    subprocess.run(
                        [
                            "docker",
                            "exec",
                            postgres,
                            "pg_isready",
                            "-h",
                            "127.0.0.1",
                            "-U",
                            "downloader",
                            "-d",
                            "downloader",
                        ],
                        stdout=subprocess.DEVNULL,
                    ).returncode
                    == 0
                )
            )
            native("setup")
            config = bundle / "config/native.yml"
            data = config.read_text()
            changed = data.replace("REPLACE_WITH_POSTGRES_PASSWORD", password)
            for original, address in (
                ("5432", db),
                ("6379", redis),
                ("4222", nats),
            ):
                changed = changed.replace(f"127.0.0.1:{original}", address)
            config.write_text(changed)
            native("setup", stdout=subprocess.DEVNULL)
            assert config.read_text() == changed
            native("migrate")
            api, web = port(), port()
            env.update(
                PAPILIO_API_PORT=api, PAPILIO_WEB_LISTEN=f"127.0.0.1:{web}"
            )
            for role in (
                "api",
                "events",
                "outbox",
                "worker",
                "scheduler",
                "web",
            ):
                with (Path(directory) / f"{role}.log").open("w") as log:
                    processes[role] = subprocess.Popen(
                        ["bash", "native.sh", role],
                        cwd=bundle,
                        env=env,
                        start_new_session=True,
                        stdout=log,
                        stderr=log,
                    )

            def healthy():
                try:
                    urlopen(
                        f"http://127.0.0.1:{web}/api/admin/users", timeout=2
                    )
                except HTTPError as error:
                    return error.code == 401
                return False

            wait_for(healthy)
            assert all(
                process.poll() is None for process in processes.values()
            )
            with urlopen(
                f"http://127.0.0.1:{web}/mini-app/", timeout=3
            ) as response:
                assert b"/mini-app/assets/" in response.read()
            schema = docker(
                "exec",
                postgres,
                "psql",
                "-U",
                "downloader",
                "-d",
                "downloader",
                "-Atc",
                "SELECT backend FROM tbl_storage_configs",
            )
            assert schema == "local"
            print(
                json.dumps(
                    {"version": version, "native_roles": sorted(processes)}
                )
            )
        except Exception:
            for role in processes:
                print(
                    f"{role}: exit={processes[role].poll()}", file=sys.stderr
                )
            raise
        finally:
            for process in processes.values():
                if process.poll() is None:
                    os.killpg(process.pid, signal.SIGTERM)
            for process in processes.values():
                try:
                    process.wait(timeout=8)
                except subprocess.TimeoutExpired:
                    os.killpg(process.pid, signal.SIGKILL)
                    process.wait()
            if containers:
                docker("stop", *containers)


if __name__ == "__main__":
    main(str(Path(sys.argv[1]).resolve()))
