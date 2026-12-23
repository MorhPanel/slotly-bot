from dataclasses import replace
from unittest.mock import AsyncMock

import pytest
from aiogram.fsm.context import FSMContext
from aiogram.fsm.storage.base import StorageKey
from aiogram.fsm.storage.memory import MemoryStorage
from test_booking import proposal

from bot import texts
from bot.config import Settings
from bot.database.connection import connect, initialize
from bot.handlers.context import Screen
from bot.main import dispatch
from bot.services.booking import Forbidden, change, reserve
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


async def test_approval_to_review(cfg: Settings, monkeypatch: pytest.MonkeyPatch) -> None:
    cfg = replace(cfg, auto=False)
    bot = AsyncMock()
    row = await reserve(cfg, 2, await proposal(cfg))
    assert row["status"] == "pending"

    def action_for(uid: int, label: str) -> str:
        for call in bot.send_message.await_args_list:
            markup = call.kwargs["reply_markup"]
            if call.args[0] == uid and markup:
                for line in markup.inline_keyboard:
                    for button in line:
                        if button.text == label and button.callback_data:
                            return button.callback_data.removeprefix("!")
        pytest.fail(f"Missing notification button: {label}")

    async with connect(cfg) as db:
        storage = MemoryStorage()

        async def act(uid: int, action: str, text: str = "") -> None:
            state = FSMContext(storage, StorageKey(1, uid, uid))
            screen = Screen(
                cfg,
                db,
                {"id": uid},
                AsyncMock(text=text),
                state,
                await state.get_data(),
                False,
                await state.get_state(),
            )
            await dispatch(screen, action)

        await send_due(bot, cfg)
        approval = action_for(1, texts.APPROVE)
        with pytest.raises(Forbidden):
            await act(2, approval)
        await act(1, approval)
        with pytest.raises(Forbidden):
            await act(1, approval)

        now = row["start_at"] - 86400
        monkeypatch.setattr("bot.services.notifications.time", lambda: now)
        monkeypatch.setattr("bot.services.booking.time", lambda: now)
        await send_due(bot, cfg)
        await act(2, action_for(2, texts.ATTEND))
        assert (await db.one("SELECT attendance_confirmed FROM bookings"))["attendance_confirmed"]

        now = row["start_at"] - 7200
        bot.reset_mock()
        await send_due(bot, cfg)
        bot.send_message.assert_awaited_once()
        markup = bot.send_message.await_args.kwargs["reply_markup"]
        assert markup.inline_keyboard[0][0].url == texts.MAP

        now = row["end_at"]
        await change(cfg, 1, row["id"], 1, "completed", True)
        now += 60
        await send_due(bot, cfg)
        invitation = action_for(2, texts.RATE)
        await act(2, invitation)
        await act(2, "stars:5")
        await act(2, "input", "Excellent visit")
        with pytest.raises(Forbidden):
            await act(2, invitation)
        assert await db.all("SELECT rating, comment FROM reviews") == [
            {"rating": 5, "comment": "Excellent visit"}
        ]
