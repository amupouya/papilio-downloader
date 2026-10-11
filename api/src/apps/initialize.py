from alembic import command
from alembic.config import Config

from src.config.settings import load_settings


def initialize() -> None:
    load_settings()
    command.upgrade(Config("api/alembic.ini"), "head")


if __name__ == "__main__":
    initialize()
