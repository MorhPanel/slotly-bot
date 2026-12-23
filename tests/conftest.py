from pathlib import Path
from zoneinfo import ZoneInfo

import pytest

from bot.config import Settings
from bot.database.connection import connect, initialize


@pytest.fixture
async def cfg(tmp_path: Path) -> Settings:
    config = Settings(
        "",
        (1,),
        (),
        ZoneInfo("America/New_York"),
        tmp_path / "test.db",
        True,
        30,
        15,
        10,
        120,
        180,
        0.7,
        0.1,
        tmp_path / "test.log",
    )
    await initialize(config)
    async with connect(config) as db:
        await db.register(2, None, "Example")
    return config
