"""Bounded WARP supervision within the dedicated source network namespace."""

import json
import os
import signal
import subprocess
import time
import urllib.request
from pathlib import Path

READY = Path("/run/warp-readiness/ready")
stop = False


def run(*args, timeout=15):
    return subprocess.run(
        args, capture_output=True, text=True, timeout=timeout
    )


def cli(*args):
    return run("warp-cli", "--accept-tos", *args)


def connected() -> bool:
    try:
        status = cli("status")
        return status.returncode == 0 and any(
            line.strip() == "Status update: Connected"
            for line in status.stdout.splitlines()
        )
    except (OSError, subprocess.TimeoutExpired):
        return False


def verified_tunnel() -> bool:
    try:
        opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
        with opener.open(
            "https://www.cloudflare.com/cdn-cgi/trace", timeout=10
        ) as r:
            return r.status == 200 and b"warp=on" in r.read(8192).splitlines()
    except (OSError, ValueError):
        return False


def publish_ready(ready: bool):
    if ready:
        temporary = READY.with_suffix(".tmp")
        temporary.write_bytes(b"ready\n")
        temporary.replace(READY)
    else:
        READY.unlink(missing_ok=True)


def stopping(*args):
    global stop
    stop = True
    publish_ready(False)


def main():
    signal.signal(signal.SIGTERM, stopping)
    signal.signal(signal.SIGINT, stopping)
    READY.parent.mkdir(parents=True, exist_ok=True)
    publish_ready(False)
    # Install before starting the tunnel or exposing any readiness marker.
    subprocess.run(["nft", "-f", "/opt/pd-warp/firewall.nft"], check=True)
    Path("/run/dbus").mkdir(parents=True, exist_ok=True)
    subprocess.run(["dbus-uuidgen", "--ensure=/run/machine-id"], check=True)
    processes = []
    try:
        processes.append(
            subprocess.Popen(
                [
                    "dbus-daemon",
                    "--nofork",
                    "--nopidfile",
                    "--config-file=/opt/pd-warp/dbus.conf",
                ],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
        )
        processes.append(
            subprocess.Popen(
                ["/opt/warp/bin/warp-svc"],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                env=dict(os.environ, RUST_LOG="error"),
            )
        )
        for _ in range(30):
            if stop or any(p.poll() is not None for p in processes):
                return
            if cli("status").returncode == 0:
                break
            time.sleep(1)
        else:
            raise RuntimeError("warp_start_unavailable")
        if cli("registration", "show").returncode:
            if cli("registration", "new").returncode:
                raise RuntimeError("warp_registration_unavailable")
        for command in [
            ("tunnel", "protocol", "set", "MASQUE"),
            ("mode", "warp+doh"),
            ("connect",),
        ]:
            if cli(*command).returncode:
                raise RuntimeError("warp_configuration_unavailable")
        verified, was_ready, last_connect = False, False, 0.0
        while not stop:
            if any(p.poll() is not None for p in processes):
                raise RuntimeError("warp_process_unavailable")
            available = connected()
            if available and not verified:
                verified = verified_tunnel()
            if not available:
                verified = False
            ready = available and verified
            publish_ready(ready)
            if ready != was_ready:
                print(json.dumps({"warp_ready": ready}), flush=True)
                was_ready = ready
            if not available and time.monotonic() - last_connect >= 30:
                cli("connect")
                last_connect = time.monotonic()
            # Keep marker lifetime below the source adapter's 15-second bound.
            for _ in range(5):
                if stop:
                    break
                time.sleep(1)
    finally:
        publish_ready(False)
        for process in reversed(processes):
            process.terminate()
        for process in reversed(processes):
            try:
                process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait()


if __name__ == "__main__":
    try:
        main()
    except Exception:
        publish_ready(False)
        # Do not print daemon/CLI exceptions or local registration secrets.
        print(
            json.dumps({"warp_ready": False, "error": "warp_unavailable"}),
            flush=True,
        )
        raise SystemExit(1) from None
