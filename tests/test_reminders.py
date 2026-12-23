from unittest.mock import AsyncMock

from test_booking import proposal

from bot.config import Settings
from bot.database.connection import connect, initialize
from bot.services.booking import reserve
from bot.services.notifications import send_due


async def test_restart_notifications(cfg: Settings) -> None:
    await reserve(cfg, 2, await proposal(cfg))
    await initialize(cfg)
    bot = AsyncMock()
    async with connect(cfg) as db:
        await db.run("UPDATE notifications SET scheduled_at=0 WHERE type='remind24'")
    await send_due(bot, cfg)
    await send_due(bot, cfg)
    assert bot.send_message.await_count == 3
