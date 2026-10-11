from pathlib import Path

from aiogram.types import FSInputFile


def artwork(name: str) -> FSInputFile:
    if name not in {"welcome", "download", "complete"}:
        raise ValueError("Unknown artwork")
    return FSInputFile(Path(__file__).parent / f"{name}.png")
