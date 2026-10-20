import unicodedata


def same_credit(expected: str, actual: str) -> bool:
    def normalize(value: str) -> str:
        return " ".join(
            unicodedata.normalize("NFKC", value).casefold().split()
        )

    return normalize(expected) == normalize(actual)
