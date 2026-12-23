import asyncio
from time import time

import pytest

from bot.config import Settings
from bot.database.connection import Record, connect
from bot.services.availability import availability
from bot.services.booking import Forbidden, Unavailable, change, reserve
from bot.utils.validators import phone


async def proposal(cfg: Settings) -> Record:
    async with connect(cfg) as db:
        await db.register(3, None, "Other")
        grid = await availability(db, cfg, 1, 1, int(time()) + 86400)
    return dict(
        sid=1,
        bid=1,
        service="Classic Haircut",
        duration=30,
        price=2500,
        start=next(s for day in grid.values() for s in day),
        name="Test",
        phone="+12025550123",
    )


async def test_race(cfg: Settings) -> None:
    data = await proposal(cfg)
    results = await asyncio.gather(*(reserve(cfg, i, data) for i in (2, 3)), return_exceptions=True)
    assert sum(isinstance(r, Unavailable) for r in results) == 1
    assert sum(isinstance(r, dict) for r in results) == 1


async def test_cancel_and_move(cfg: Settings) -> None:
    data = await proposal(cfg)
    first = await reserve(cfg, 2, data)
    await reserve(cfg, 3, {**data, "bid": 2})
    with pytest.raises(Forbidden):
        await change(cfg, 3, first["id"], 0, "cancelled", False)
    with pytest.raises(Unavailable):
        await reserve(cfg, 2, {**data, "move": first["id"], "revision": 0, "start": 0})
    async with connect(cfg) as db:
        assert (await db.one("SELECT * FROM bookings WHERE id=?", first["id"]))["start_at"] == data[
            "start"
        ]
    await change(cfg, 2, first["id"], 0, "cancelled", False)
    assert (await reserve(cfg, 2, data))["status"] == "confirmed"


def test_phone() -> None:
    assert not phone("++000")
    assert phone("+1 (202) 555-0123") == "+12025550123"
