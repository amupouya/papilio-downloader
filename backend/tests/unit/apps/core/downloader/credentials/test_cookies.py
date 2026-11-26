import pytest
from pydantic import SecretStr

from src.apps.core.downloader.credentials.domain.cookies import YouTubeCookies
from src.apps.core.downloader.credentials.domain.errors import CredentialError

pytestmark = pytest.mark.unit


def test_browser_export_keeps_only_youtube_cookies() -> None:
    source = SecretStr(
        "# Netscape HTTP Cookie File\n"
        ".youtube.com\tTRUE\t/\tTRUE\t0\tYT\tallowed\n"
        "#HttpOnly_www.youtube.com\tFALSE\t/\tTRUE\t0\tYT2\tother_allowed\n"
        ".example.org\tTRUE\t/\tTRUE\t0\tSECRET\tignored\n"
        "youtube.com.example.org\tFALSE\t/\tTRUE\t0\tFAKE\tignored\n"
    )
    selected = YouTubeCookies.select(source).get_secret_value()
    assert "ignored" not in selected
    assert "other_allowed" in selected
    assert "\tYT\tallowed\n" in selected


def test_invalid_youtube_cookie_does_not_disclose_its_value() -> None:
    source = SecretStr(
        "# Netscape HTTP Cookie File\n"
        ".youtube.com\tTRUE\t/\tTRUE\tinvalid\tYT\tprivate_value\n"
    )
    with pytest.raises(CredentialError, match="^invalid_youtube_cookie_file$"):
        YouTubeCookies.select(source)
