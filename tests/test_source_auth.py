import secrets
import socket
from datetime import datetime, timedelta, timezone
from unittest.mock import AsyncMock, patch

import pytest
from pydantic import SecretStr

from src.config.settings import Runtime
from src.modules.source_auth.domain.cookies import parse_export
from src.modules.source_auth.domain.records import SessionFailure
from src.modules.source_auth.infra.cipher import AccountCipher
from src.modules.source_auth.infra.probe import (
    AuthResolver,
    validate_auth_endpoint,
)


def test_configured_youtube_account_requires_session_encryption_key():
    with pytest.raises(ValueError, match="requires source_session_key"):
        Runtime(service_key="x" * 32, youtube_account="operator")

    config = Runtime(
        service_key="x" * 32,
        youtube_account="operator",
        source_session_key=SecretStr(secrets.token_urlsafe(32)),
    )
    assert config.youtube_account == "operator"


def cookie_export(value="test-login-value") -> bytes:
    expiry = int((datetime.now(timezone.utc) + timedelta(days=30)).timestamp())
    return (
        "# Netscape HTTP Cookie File\n"
        f".youtube.com\tTRUE\t/\tTRUE\t{expiry}\tLOGIN_INFO\t{value}\n"
        f".youtube.com\tTRUE\t/\tTRUE\t{expiry}\tSAPISID\ttest-session-value\n"
        f".unrelated.example\tTRUE\t/\tTRUE\t{expiry}\tPRIVATE\tunrelated-value\n"
    ).encode()


def test_cookie_import_restricts_domains_and_does_not_expose_values_in_repr():
    parsed = parse_export(
        cookie_export(), 1_000_000, datetime.now(timezone.utc)
    )
    assert b"unrelated-value" not in parsed.data
    assert "test-login-value" not in repr(parsed)
    assert parsed.expires_at is not None


def test_expired_or_guest_cookies_cannot_be_imported_as_authenticated():
    payload = (
        b"# Netscape HTTP Cookie File\n"
        b".youtube.com\tTRUE\t/\tTRUE\t1\tLOGIN_INFO\told\n"
    )
    with pytest.raises(SessionFailure, match="source_login_required"):
        parse_export(payload, 1_000_000, datetime.now(timezone.utc))


def test_encrypted_session_is_bound_to_account_and_rejects_tampering():
    config = Runtime(
        service_key="x" * 32,
        source_session_key=SecretStr(secrets.token_urlsafe(32)),
    )
    cipher = AccountCipher(config)
    original = cookie_export()
    sealed = cipher.seal(original, "youtube", "account-a")
    assert "test-login-value" not in sealed
    assert (
        cipher.open(
            sealed, config.source_session_key_id, "youtube", "account-a"
        )
        == original
    )
    with pytest.raises(SessionFailure, match="source_auth_integrity"):
        cipher.open(
            sealed, config.source_session_key_id, "youtube", "account-b"
        )
    changed = "A" if sealed[20] != "A" else "B"
    with pytest.raises(SessionFailure, match="source_auth_integrity"):
        cipher.open(
            sealed[:20] + changed + sealed[21:],
            config.source_session_key_id,
            "youtube",
            "account-a",
        )


@pytest.mark.parametrize(
    "endpoint",
    [
        "http://www.youtube.com/",
        "https://user:password@www.youtube.com/",
        "https://www.youtube.com:8000/",
        "https://127.0.0.1/",
        "https://youtube.com.attacker.example/",
    ],
)
def test_auth_probe_never_sends_cookies_to_an_untrusted_endpoint(endpoint):
    with pytest.raises(ValueError, match="unsafe_url"):
        validate_auth_endpoint(endpoint)


async def test_auth_cookie_connection_rejects_mixed_public_and_private_dns():
    loop = __import__("asyncio").get_running_loop()
    records = [
        (socket.AF_INET, socket.SOCK_STREAM, 6, "", ("8.8.8.8", 443)),
        (socket.AF_INET, socket.SOCK_STREAM, 6, "", ("127.0.0.1", 443)),
    ]
    with patch.object(loop, "getaddrinfo", AsyncMock(return_value=records)):
        with pytest.raises(ValueError, match="unsafe_url"):
            await AuthResolver().resolve("www.youtube.com", 443)
