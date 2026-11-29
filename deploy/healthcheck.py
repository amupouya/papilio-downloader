"""Probe the application's existing protected HTTP route."""

from urllib.error import HTTPError
from urllib.request import urlopen


def main() -> None:
    """Require HTTP routing and native authentication to be available."""
    try:
        with urlopen("http://127.0.0.1:8080/admin/users", timeout=3):
            raise RuntimeError("The API did not reject an anonymous request")
    except HTTPError as error:
        if error.code != 401:
            raise


if __name__ == "__main__":
    main()
