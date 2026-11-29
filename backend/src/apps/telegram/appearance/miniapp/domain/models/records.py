from papilio.infra.db.schema.entity import PersistenceEntity
from papilio.infra.db.schema.fields import EnumField, ForeignKeyField

from ..enums.templates import MiniAppTemplate


class MiniAppAppearanceModel(PersistenceEntity):
    id: int = ForeignKeyField(
        "tbl_telegram_bots.id", primary_key=True, ondelete="CASCADE"
    )
    template: MiniAppTemplate = EnumField(MiniAppTemplate, length=16)
    brand_name: str | None = None
    tagline: str | None = None
    accent: str | None = None
    light_background: str | None = None
    dark_background: str | None = None
    logo_file_id: int | None = ForeignKeyField(
        "tbl_telegram_images.file_id", default=None, ondelete="SET NULL"
    )
