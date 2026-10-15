"""Apply this bot's supplied profile artwork through an operator invocation."""

import asyncio
import json

from downloader_bot.config.settings import BotSettings
from downloader_bot.infra.bot import create_bot
from downloader_bot.infra.branding import BotBranding


async def main() -> None:
    settings = BotSettings.from_config()
    bot = create_bot(settings)
    try:
        branding = BotBranding(bot)
        await branding.configure()
        await branding.profile_photo()
        me = await bot.get_me()
        photos = await bot.get_user_profile_photos(me.id, limit=1)
        assert photos.total_count > 0
        print(json.dumps({"username": me.username, "profile_photo": True}))
    finally:
        await bot.session.close()


if __name__ == "__main__":
    asyncio.run(main())
