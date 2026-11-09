"""Rejoin the WARP network when its restart strands the unknown extractor."""

import fcntl
import json
import os
import subprocess
from pathlib import Path

ROOT = Path("/opt/papilio-downloader/recovered")
PROJECT = "papilio-downloader"
COMPOSE_FILES = (
    "compose.yml",
    "deploy/compose.local-bot-api.yml",
    "deploy/compose.capacity.yml",
    "deploy/compose.unknown-warp.yml",
)


def docker(*args: str, timeout: int = 15) -> str:
    return subprocess.check_output(
        ["docker", *args],
        cwd=ROOT,
        text=True,
        stderr=subprocess.DEVNULL,
        timeout=timeout,
    )


def inspect(role: str) -> dict:
    return json.loads(docker("inspect", f"{PROJECT}-{role}-1"))[0]


def namespace(container: dict) -> str:
    return os.readlink(f"/proc/{int(container['State']['Pid'])}/ns/net")


def reconcile() -> str:
    warp, helper = inspect("warp"), inspect("unknown-engine")
    if (
        not warp["State"]["Running"]
        or warp["State"].get("Health", {}).get("Status") != "healthy"
        or not helper["State"]["Running"]
    ):
        return "waiting"
    # An intentionally stopped helper stays stopped. Only the deployed,
    # project-owned pair using Docker's shared network mode is eligible.
    for role, container in (("warp", warp), ("unknown-engine", helper)):
        if (
            container["Config"]["Labels"].get("com.docker.compose.project")
            != PROJECT
            or container["Config"]["Labels"].get("com.docker.compose.service")
            != role
        ):
            raise ValueError("unexpected_project")
    if not helper["HostConfig"]["NetworkMode"].startswith("container:"):
        raise ValueError("unexpected_network_target")
    if namespace(warp) == namespace(helper):
        return "current"
    # Recheck before mutation: the tunnel must remain the same healthy process.
    current = inspect("warp")
    if (
        current["Id"] != warp["Id"]
        or current["State"]["Pid"] != warp["State"]["Pid"]
        or current["State"].get("Health", {}).get("Status") != "healthy"
    ):
        return "waiting"
    args = ["compose", "-p", PROJECT, "--env-file", ".env"]
    for path in COMPOSE_FILES:
        args.extend(("-f", path))
    config = json.loads(docker(*args, "config", "--format", "json"))
    if (
        config["services"]["unknown-engine"]["image"]
        != helper["Config"]["Image"]
    ):
        raise ValueError("helper_release_changed")
    docker(
        *args,
        "up",
        "-d",
        "--no-deps",
        "--no-build",
        "--pull",
        "never",
        "--force-recreate",
        "--timeout",
        "650",
        "unknown-engine",
        timeout=700,
    )
    repaired, current = inspect("unknown-engine"), inspect("warp")
    if (
        current["Id"] != warp["Id"]
        or not repaired["State"]["Running"]
        or namespace(repaired) != namespace(current)
    ):
        raise ValueError("network_repair_incomplete")
    return "repaired"


def main() -> int:
    with Path("/run/lock/papilio-downloader-unknown-network.lock").open(
        "a"
    ) as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            return 0
        try:
            outcome = reconcile()
        except (
            OSError,
            ValueError,
            KeyError,
            IndexError,
            TypeError,
            subprocess.SubprocessError,
        ):
            # Docker inspect/config errors must never disclose secrets.
            print('{"unknown_network":"check_failed"}', flush=True)
            return 1
        if outcome == "repaired":
            print('{"unknown_network":"repaired"}', flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
