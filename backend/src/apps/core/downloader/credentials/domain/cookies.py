from pydantic import SecretStr

from src.apps.core.downloader.credentials.domain.errors import CredentialError


class YouTubeCookies:
    _HEADER = "# Netscape HTTP Cookie File"
    _HEADERS = {_HEADER, "# HTTP Cookie File"}
    max_import_bytes = 2 * 1024 * 1024
    max_cookie_bytes = 16 * 1024

    @classmethod
    def select(cls, source: SecretStr) -> SecretStr:
        """Keep validated Netscape rows for YouTube and discard other sites."""
        raw = source.get_secret_value()
        try:
            size = len(raw.encode())
        except UnicodeEncodeError:
            raise CredentialError("invalid_youtube_cookie_file") from None
        if size > cls.max_import_bytes:
            raise CredentialError("youtube_cookie_file_too_large")
        lines = raw.splitlines()
        if not lines or lines[0].removeprefix("\ufeff") not in cls._HEADERS:
            raise CredentialError("invalid_youtube_cookie_file")

        selected = [cls._HEADER]
        for line in lines[1:]:
            domain = line.partition("\t")[0].removeprefix("#HttpOnly_")
            host = domain.lstrip(".").lower()
            if host != "youtube.com" and not host.endswith(".youtube.com"):
                continue
            columns = line.split("\t")
            if len(columns) != 7:
                raise CredentialError("invalid_youtube_cookie_file")
            _, suffix, path, secure, expires, name, _ = columns
            if (
                suffix != ("TRUE" if domain.startswith(".") else "FALSE")
                or not path.startswith("/")
                or secure not in {"TRUE", "FALSE"}
                or (
                    expires and not (expires.isascii() and expires.isdecimal())
                )
                or not name
                or not line.isascii()
                or any(
                    ord(c) < 32 and c != "\t" or ord(c) == 127 for c in line
                )
            ):
                raise CredentialError("invalid_youtube_cookie_file")
            selected.append(line)
        if len(selected) == 1:
            raise CredentialError("youtube_cookies_missing")
        cookie_file = "\n".join(selected) + "\n"
        if len(cookie_file) > cls.max_cookie_bytes:
            raise CredentialError("youtube_cookie_file_too_large")
        return SecretStr(cookie_file)
