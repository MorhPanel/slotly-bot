from unittest.mock import AsyncMock

from aiogram.fsm.context import FSMContext
from aiogram.fsm.storage.base import StorageKey
from aiogram.fsm.storage.memory import MemoryStorage

from bot.config import Settings
from bot.database.connection import connect
from bot.handlers.context import Screen
from bot.main import dispatch
from bot.utils.calendar import calendar_file


async def test_flow(cfg: Settings) -> None:
    state = FSMContext(MemoryStorage(), StorageKey(1, 2, 2))
    message = AsyncMock()
    async with connect(cfg) as db:
        client = await db.one("SELECT * FROM users WHERE id=2")

        async def send(action: str, text: str = "") -> list[str]:
            message.text = text
            message.contact = None
            c = Screen(
                cfg,
                db,
                client,
                message,
                state,
                await state.get_data(),
                False,
                await state.get_state(),
            )
            await dispatch(c, action)
            return [
                (b.callback_data or "").partition("|")[2]
                for row in message.answer.call_args.kwargs["reply_markup"].inline_keyboard
                for b in row
                if b.text != "–"
            ]

        await send("book")
        await send("service:1")
        dates = await send("barber:0")
        if not any(x.startswith("day:") for x in dates):
            dates = await send(next(x for x in dates if x.startswith("dates:")))
        times = await send(next(x for x in dates if x.startswith("day:")))
        await send(times[0])
        await send("input", "<Example>")
        await send("input", "+12025550123")
        await send("skip")
        await send("save")
        row = await db.one("SELECT * FROM bookings")
        assert row["client_name"] == "<Example>"
        assert b"DTSTART:" in calendar_file(row)
        assert "view:1" in await send("future:0")
