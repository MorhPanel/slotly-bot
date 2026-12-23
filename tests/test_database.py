from aiogram.fsm.storage.base import StorageKey

from bot.config import Settings
from bot.database.connection import connect, initialize
from bot.database.storage import SQLiteStorage


async def test_restart(cfg: Settings) -> None:
    key = StorageKey(1, 2, 2)
    await SQLiteStorage(cfg).set_data(key, {"service": 3})
    await initialize(cfg)
    assert (await SQLiteStorage(cfg).get_data(key))["service"] == 3
    async with connect(cfg) as db:
        await db.register(2, None, "O'Brien")
        assert len(await db.all("SELECT * FROM users")) == 1
        assert len(await db.all("SELECT * FROM services")) == 6
