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
