import pytest

from src.modules.sources.infra.failures import failure_code


def test_tls_block_is_not_reported_as_a_login_problem():
    error = ValueError(
        "This request has been blocked due to its TLS fingerprint. "
        "If you are okay with compromising your security/cookies, try HTTP."
    )
    assert failure_code(error) == "source_unavailable"


@pytest.mark.parametrize(
    "message",
    [
        "Sign in to confirm you are not a bot",
        "You need to log in to access this content",
        "This content is unreachable. Use --cookies for the authentication.",
    ],
)
def test_authentication_messages_remain_typed(message):
    assert failure_code(ValueError(message)) == "login_required"


def test_private_address_failure_wins_over_an_authentication_hint():
    assert (
        failure_code(ValueError("unsafe_url; try cookies for login"))
        == "unsafe_url"
    )


@pytest.mark.parametrize("status", [401, 403, 404, 429, 503])
def test_wrapped_http_failure_keeps_only_status(status):
    from urllib.error import HTTPError

    from yt_dlp.utils import DownloadError, ExtractorError

    from src.modules.sources.infra.failures import failure_diagnostic

    secret = "https://private.example/video?token=do-not-report"
    original = HTTPError(secret, status, secret, {}, None)
    wrapped = ExtractorError(secret, cause=original)
    error = DownloadError(secret, (type(wrapped), wrapped, None))
    assert failure_diagnostic(error) == {
        "reason": "http_error",
        "http_status": status,
    }
    # Diagnostics do not change admission, retry or user-visible error policy.
    assert failure_code(error) == "source_unavailable"


@pytest.mark.parametrize(
    "message,reason",
    [
        ("Unsupported URL: https://private.example/token", "unsupported"),
        ("Blocked due to its TLS fingerprint", "tls_fingerprint"),
        ("You must sign in", "authentication"),
        ("HTTP Error 403: Forbidden", "http_error"),
        ("HTTP Error 4030: invalid", "unknown"),
    ],
)
def test_diagnostic_does_not_return_upstream_text(message, reason):
    from src.modules.sources.infra.failures import failure_diagnostic

    result = failure_diagnostic(ValueError(message))
    assert result["reason"] == reason
    assert set(result) <= {"reason", "http_status"}
    assert message not in str(result)


def test_diagnostic_cycles_and_unsafe_nested_failure():
    from src.modules.sources.infra.failures import failure_diagnostic

    first = ValueError("HTTP Error 403: login required")
    second = OSError("unsafe_url")
    first.__cause__, second.__cause__ = second, first
    assert failure_diagnostic(first) == {"reason": "unsafe_url"}


def test_diagnostic_log_ignores_untrusted_fields(caplog):
    from src.modules.sources.infra.failures import log_source_diagnostic

    job = "abce0606-5683-4d15-af53-f81e5cad05b1"
    log_source_diagnostic(
        job,
        "extractor",
        {
            "reason": "http_error",
            "http_status": 403,
            "url": "https://private.example/token",
            "error": "private-secret",
        },
    )
    assert "job=" + job in caplog.text
    assert "stage=extractor reason=http_error http_status=403" in caplog.text
    assert "private" not in caplog.text
    caplog.clear()
    log_source_diagnostic(
        job,
        "extractor",
        {"reason": "private-secret", "http_status": "private-secret"},
    )
    assert "reason=unknown http_status=None" in caplog.text
    assert "private" not in caplog.text
    caplog.clear()
    log_source_diagnostic("private-secret", "extractor", {})
    log_source_diagnostic(job, "private-secret", {})
    assert not caplog.text
