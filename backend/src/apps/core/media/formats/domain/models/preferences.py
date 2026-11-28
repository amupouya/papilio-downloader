from papilio.infra.db.schema.entity import PersistenceEntity
from papilio.infra.db.schema.fields import EnumField, ForeignKeyField

from src.apps.core.media.formats.domain.options import OutputFormat


class FormatPreferenceModel(PersistenceEntity):
    id: int = ForeignKeyField(
        "tbl_user_profiles.id", primary_key=True, ondelete="CASCADE"
    )
    output_format: OutputFormat = EnumField(OutputFormat, length=16)
