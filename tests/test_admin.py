from unittest.mock import AsyncMock

from aiogram.fsm.context import FSMContext
from aiogram.fsm.storage.base import StorageKey
from aiogram.fsm.storage.memory import MemoryStorage

from bot import texts as t
from bot.config import Settings
from bot.database.connection import connect
from bot.handlers.context import Screen
from bot.main import dispatch
from bot.services.export import safe


async def test_admin(cfg: Settings) -> None:
    state = FSMContext(MemoryStorage(), StorageKey(1, 1, 1))
    message = AsyncMock()
    async with connect(cfg) as db:
        screen = Screen(cfg, db, {"id": 2}, message, state, {}, False, None)
        await dispatch(screen, "admin:toggle:services:1")
        message.answer.assert_awaited_with(
            t.DENIED, reply_markup=message.answer.call_args.kwargs["reply_markup"]
        )
        assert (await db.one("SELECT is_active FROM services WHERE id=1"))["is_active"]
        screen.user = {"id": 1}
        for action in (
            "admin",
            "admin:bookings",
            "admin:list:pending",
            "admin:stats",
            "admin:clients",
            "admin:client:2",
            "admin:services",
            "admin:barbers",
            "admin:skills:1",
            "admin:item:barbers:1",
            "admin:blocks:1",
            "admin:prompt:hours:1",
        ):
            await dispatch(screen, action)
        screen.step = await state.get_state()
        message.text = "Mon 11:00 17:00"
        await dispatch(screen, "input")
        assert (await db.one("SELECT * FROM working_hours WHERE weekday=0 AND barber_id=1"))[
            "start_time"
        ] == "11:00"
        assert safe(" =1+1").startswith("'")
