from datetime import datetime
from unittest.mock import AsyncMock

from test_booking import proposal

from bot.config import Settings
from bot.database.connection import connect
from bot.services.notifications import waitlist


async def test_waitlist(cfg: Settings) -> None:
    data = await proposal(cfg)
    day = str(datetime.fromtimestamp(data["start"], cfg.zone).date())
    async with connect(cfg) as db:
        await db.run(
            "INSERT INTO waitlist(user_id,service_id,barber_id,requested_date) VALUES(2,1,1,?)", day
        )
        await db.run(
            "INSERT INTO blocked_slots(barber_id,start_at,end_at) VALUES(1,0,?)",
            data["start"] + 86400,
        )
    bot = AsyncMock()
    await waitlist(bot, cfg)
    bot.send_message.assert_not_awaited()
    async with connect(cfg) as db:
        await db.run("DELETE FROM blocked_slots")
    await waitlist(bot, cfg)
    await waitlist(bot, cfg)
    bot.send_message.assert_awaited_once()
