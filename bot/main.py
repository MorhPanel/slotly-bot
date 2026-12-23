import asyncio
import logging

from aiogram import Bot, Dispatcher, F
from aiogram.client.default import DefaultBotProperties
from aiogram.exceptions import TelegramForbiddenError
from aiogram.fsm.context import FSMContext
from aiogram.fsm.storage.memory import SimpleEventIsolation
from aiogram.types import CallbackQuery, ErrorEvent, Message

from bot import texts as t
from bot.config import load
from bot.database.connection import connect, initialize
from bot.database.storage import SQLiteStorage
from bot.handlers.admin.dashboard import dashboard, jobs
from bot.handlers.booking import booking
from bot.handlers.context import Screen
from bot.handlers.my_bookings import OPERATIONS, manage
from bot.handlers.reviews import extras
from bot.handlers.user import information
from bot.middlewares.antiflood import AntiFlood, Retry
from bot.services.booking import Forbidden
from bot.services.notifications import deliver
from bot.services.scheduler import start
from bot.states.flow import Flow
from bot.utils.logging import configure, describe


async def dispatch(c: Screen, action: str) -> None:
    op = action.partition(":")[0]
    if op in ("home", "contact", "faq", "answer"):
        c.data.clear()
        return await c.show(*information(action))
    if op == "id":
        return await c.show(t.ID.format(c.uid))
    if op == "admin" or (op == "input" and c.step in (Flow.admin.state, Flow.broadcast.state)):
        return await dashboard(c, action)
    if op in OPERATIONS:
        return await manage(c, action)
    if op in ("rate", "stars", "nocomment", "wait", "leave") or (
        op == "input" and c.step == Flow.review.state
    ):
        return await extras(c, action)
    await booking(c, action)


async def main() -> None:
    cfg = load()
    configure(cfg)
    bot = Bot(cfg.token, default=DefaultBotProperties(parse_mode="HTML"))
    await initialize(cfg)
    dp = Dispatcher(storage=SQLiteStorage(cfg), events_isolation=SimpleEventIsolation())
    bot.session.middleware(Retry())
    throttle = AntiFlood(cfg.flood)
    dp.message.middleware(throttle)
    dp.callback_query.middleware(throttle)

    @dp.errors()
    async def errors(event: ErrorEvent) -> bool:
        update = event.update
        source = update.callback_query or update.message
        if isinstance(event.exception, TelegramForbiddenError):
            return True
        summary = describe(event.exception)
        logging.error("%s", summary)
        if source and source.from_user:
            await deliver(bot, source.from_user.id, t.ERROR, [[(t.MAIN, "!home")]])
        for uid in cfg.admins:
            await deliver(bot, uid, t.ALERT.format(summary))
        return True

    async def route(m: Message, state: FSMContext, q: CallbackQuery | None = None) -> None:
        user = q.from_user if q else m.from_user
        data = await state.get_data()
        step = await state.get_state()
        if q:
            token, sep, action = (q.data or "").partition("|")
            if token.startswith("!") and not sep:
                action = token[1:]
                if action.partition(":")[0] not in OPERATIONS | {"rate", "home"}:
                    return await q.answer(t.STALE)
            elif not sep or token != data.get("_key") or action not in data.get("_actions", []):
                return await q.answer(t.STALE, show_alert=True)
            await q.answer()
            if action == "noop":
                return
        else:
            command = (m.text or "").split("@")[0]
            action = {"/start": "home", "/cancel": "home", "/admin": "admin", "/id": "id"}.get(
                command, "input"
            )
        async with connect(cfg) as db:
            await db.register(user.id, user.username, user.first_name)
            client = await db.one("SELECT * FROM users WHERE id=?", user.id)
            c = Screen(cfg, db, client, m, state, data, bool(q), step)
            if step == Flow.phone.state and action != "input" and not data.get("manual"):
                from aiogram.types import ReplyKeyboardRemove

                await m.answer(t.KEYBOARD_CLOSED, reply_markup=ReplyKeyboardRemove())
            if client["is_blocked"] and not c.admin:
                return await m.answer(t.DENIED)
            try:
                await dispatch(c, action)
            except Forbidden:
                await c.show(t.STALE)

    @dp.message(F.chat.type == "private")
    async def message(m: Message, state: FSMContext) -> None:
        await route(m, state)

    @dp.message()
    async def group(m: Message) -> None:
        if m.text and m.text.startswith("/"):
            await m.answer(t.PRIVATE)

    @dp.callback_query()
    async def callback(q: CallbackQuery, state: FSMContext) -> None:
        if isinstance(q.message, Message) and q.message.chat.id == q.from_user.id:
            await route(q.message, state, q)
        else:
            await q.answer(t.PRIVATE)

    scheduler = start(bot, cfg)
    try:
        await dp.start_polling(bot, close_bot_session=False)
    finally:
        scheduler.shutdown(wait=False)
        for task in list(jobs):
            task.cancel()
        await asyncio.gather(*jobs, return_exceptions=True)
        await asyncio.sleep(0)
        await bot.session.close()
