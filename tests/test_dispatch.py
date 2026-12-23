from dataclasses import replace
from secrets import token_hex
from unittest.mock import AsyncMock

from aiogram import Bot, Dispatcher
from aiogram.methods import AnswerCallbackQuery, EditMessageText, SendMessage
from aiogram.types import Update
from pytest import MonkeyPatch

from bot import texts as t
from bot.config import Settings
from bot.database.connection import connect
from bot.main import main


async def test_dispatch(monkeypatch: MonkeyPatch, cfg: Settings) -> None:
    monkeypatch.setattr("bot.main.load", lambda: replace(cfg, token=f"1:{token_hex(20)}", flood=0))
    request = AsyncMock(return_value=True)
    monkeypatch.setattr(Bot, "__call__", request)

    async def polling(dp: Dispatcher, bot: Bot, close_bot_session: bool) -> None:
        user = {"id": 2, "first_name": "Test", "is_bot": False}
        msg = {
            "message_id": 1,
            "from": user,
            "date": 1,
            "chat": {"id": 2, "type": "private"},
            "text": "/start",
        }
        await dp.feed_update(bot, Update.model_validate({"update_id": 1, "message": msg}))
        sent = request.call_args.args[0]
        assert isinstance(sent, SendMessage)
        assert sent.text == t.HOME
        callback = {
            "id": "abc",
            "from": user,
            "message": msg,
            "chat_instance": "2",
            "data": sent.reply_markup.inline_keyboard[0][0].callback_data,
        }
        update = Update.model_validate({"update_id": 2, "callback_query": callback})
        await dp.feed_update(bot, update)
        assert isinstance(request.call_args.args[0], EditMessageText)
        assert request.call_args.args[0].text == t.CHOOSE
        await dp.feed_update(bot, update)
        assert isinstance(request.call_args.args[0], AnswerCallbackQuery)
        assert request.call_args.args[0].text == t.STALE
        async with connect(cfg) as db:
            assert await db.one("SELECT id FROM users WHERE id=2")

    monkeypatch.setattr(Dispatcher, "start_polling", polling)
    await main()
