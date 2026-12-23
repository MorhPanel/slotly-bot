import asyncio
from time import monotonic
from typing import Any, Awaitable, Callable

from aiogram import BaseMiddleware, Bot
from aiogram.client.session.middlewares.base import BaseRequestMiddleware, NextRequestMiddlewareType
from aiogram.exceptions import TelegramRetryAfter
from aiogram.methods import TelegramMethod
from aiogram.types import CallbackQuery, Message, TelegramObject

from bot import texts as t


class AntiFlood(BaseMiddleware):
    def __init__(self, interval: float) -> None:
        self.interval = interval
        self.last: dict[int, float] = {}

    async def __call__(
        self,
        handler: Callable[[TelegramObject, dict[str, Any]], Awaitable[Any]],
        event: TelegramObject,
        data: dict[str, Any],
    ) -> Any:
        if isinstance(event, (CallbackQuery, Message)) and event.from_user:
            uid = event.from_user.id
            now = monotonic()
            if now - self.last.get(uid, -self.interval) < self.interval:
                return await event.answer(t.TOO_FAST)
            if len(self.last) > 10000:
                self.last = {
                    key: last for key, last in self.last.items() if now - last < self.interval
                }
            self.last[uid] = now
        return await handler(event, data)


class Retry(BaseRequestMiddleware):
    async def __call__(
        self, make_request: NextRequestMiddlewareType, bot: Bot, method: TelegramMethod
    ) -> Any:
        try:
            return await make_request(bot, method)
        except TelegramRetryAfter as exc:
            await asyncio.sleep(exc.retry_after + 1)
            return await make_request(bot, method)
