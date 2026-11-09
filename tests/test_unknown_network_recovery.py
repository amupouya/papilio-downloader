"""Host recovery cannot mutate unrelated roles or silently change releases."""

import copy
import json

import pytest

from deploy import reconcile_unknown_network as recovery


def container(role, pid, namespace, *, running=True, healthy=True):
    return {
        "Id": role + "-id",
        "State": {
            "Pid": pid,
            "Running": running,
            "Health": {"Status": "healthy" if healthy else "unhealthy"},
        },
        "Config": {
            "Image": "helper:pinned",
            "Labels": {
                "com.docker.compose.project": recovery.PROJECT,
                "com.docker.compose.service": role,
            },
        },
        "HostConfig": {"NetworkMode": "container:warp-id"},
        "namespace": namespace,
    }


@pytest.fixture
def pair(monkeypatch):
    state = {
        "warp": container("warp", 101, "new"),
        "unknown-engine": container("unknown-engine", 102, "old"),
    }
    calls = []
    monkeypatch.setattr(
        recovery, "inspect", lambda role: copy.deepcopy(state[role])
    )
    monkeypatch.setattr(recovery, "namespace", lambda c: c["namespace"])

    def docker(*args, **kwargs):
        calls.append(args)
        if "config" in args:
            return json.dumps(
                {"services": {"unknown-engine": {"image": "helper:pinned"}}}
            )
        state["unknown-engine"]["namespace"] = "new"
        return ""

    monkeypatch.setattr(recovery, "docker", docker)
    return state, calls


def test_rejoins_after_warp_restart_with_all_overrides(pair):
    state, calls = pair
    assert recovery.reconcile() == "repaired"
    assert state["unknown-engine"]["namespace"] == "new"
    command = calls[-1]
    assert command[-1] == "unknown-engine"
    assert "--no-deps" in command
    assert "--no-build" in command
    assert command[command.index("--pull") + 1] == "never"
    assert all(path in command for path in recovery.COMPOSE_FILES)
    assert len(calls) == 2
    assert recovery.reconcile() == "current"
    assert (
        len(calls) == 2
    )  # Subsequent timer checks never restart a healthy pair.


def test_rejoins_when_warp_container_was_replaced(pair):
    state, _ = pair
    state["warp"]["Id"] = "replacement-id"
    assert recovery.reconcile() == "repaired"


@pytest.mark.parametrize("role", ["warp", "unknown-engine"])
def test_stopped_services_remain_stopped(pair, role):
    state, calls = pair
    state[role]["State"]["Running"] = False
    assert recovery.reconcile() == "waiting"
    assert calls == []


def test_waits_for_healthy_tunnel(pair):
    state, calls = pair
    state["warp"]["State"]["Health"]["Status"] = "unhealthy"
    assert recovery.reconcile() == "waiting"
    assert calls == []


@pytest.mark.parametrize("wrong", ["project", "service", "network"])
def test_rejects_unexpected_ownership_or_network(pair, wrong):
    state, calls = pair
    helper = state["unknown-engine"]
    if wrong == "network":
        helper["HostConfig"]["NetworkMode"] = "host"
    else:
        helper["Config"]["Labels"]["com.docker.compose." + wrong] = "other"
    with pytest.raises(ValueError):
        recovery.reconcile()
    assert calls == []


def test_does_not_apply_pending_helper_release(pair, monkeypatch):
    _, calls = pair

    def config(*args, **kwargs):
        calls.append(args)
        return json.dumps(
            {"services": {"unknown-engine": {"image": "helper:pending"}}}
        )

    monkeypatch.setattr(recovery, "docker", config)
    with pytest.raises(ValueError, match="helper_release_changed"):
        recovery.reconcile()
    assert len(calls) == 1 and "config" in calls[0]


def test_tunnel_restart_during_check_defers_repair(pair, monkeypatch):
    state, calls = pair
    reads = 0

    def inspect(role):
        nonlocal reads
        result = copy.deepcopy(state[role])
        if role == "warp":
            reads += 1
            if reads > 1:
                result["State"]["Pid"] += 1
        return result

    monkeypatch.setattr(recovery, "inspect", inspect)
    assert recovery.reconcile() == "waiting"
    assert calls == []


def test_failed_rejoin_is_reported(pair, monkeypatch):
    monkeypatch.setattr(
        recovery,
        "docker",
        lambda *args, **kwargs: json.dumps(
            {"services": {"unknown-engine": {"image": "helper:pinned"}}}
        ),
    )
    with pytest.raises(ValueError, match="network_repair_incomplete"):
        recovery.reconcile()
