import asyncio
from datetime import datetime, timedelta
from html import escape
from time import time

from aiogram import Bot
from aiogram.exceptions import (
    TelegramAPIError,
    TelegramBadRequest,
    TelegramForbiddenError,
    TelegramRetryAfter,
)

from bot import texts as t
from bot.config import Settings
from bot.database.connection import Database, Record, connect
from bot.handlers.context import detail
from bot.keyboards.user import Rows, keyboard
from bot.services.availability import availability, local


async def deliver(
    bot: Bot, uid: int, text: str, rows: Rows | None = None, photo: str | None = None
) -> str:
    markup = keyboard(rows) if rows else None
    for attempt in range(3):
        try:
            if photo:
                await bot.send_photo(uid, photo, caption=text, reply_markup=markup)
            else:
                await bot.send_message(uid, text, reply_markup=markup)
            return "delivered"
        except TelegramRetryAfter as exc:
            if attempt < 2:
                await asyncio.sleep(exc.retry_after + 1)
        except TelegramForbiddenError:
            return "skipped"
        except TelegramBadRequest:
            return "failed"
        except TelegramAPIError:
            await asyncio.sleep(1)
    return "failed"


async def notify(bot: Bot, cfg: Settings, db: Database, job: Record, now: int) -> str:
    row = await db.one("SELECT * FROM bookings WHERE id=?", job["booking_id"])
    uid = job["recipient_id"]
    kind = job["type"]
    staff = kind.startswith("staff_")
    ref = f"{row['id']}:{row['revision']}"
    if row["revision"] != job["revision"]:
        return "obsolete"
    buttons: Rows = []
    if staff:
        if uid in cfg.admins:
            buttons = [[(t.VIEW, "!aview:" + ref)]]
            if row["status"] == "pending":
                buttons.insert(
                    0,
                    [
                        (t.APPROVE, "!adecide:" + ref + ":confirmed"),
                        (t.DECLINE, "!adecide:" + ref + ":declined"),
                    ],
                )
        elif not await db.one(
            "SELECT id FROM barbers WHERE id=? AND telegram_id=?", row["barber_id"], uid
        ):
            return "obsolete"
    else:
        client = await db.one("SELECT * FROM users WHERE id=? AND is_blocked=0", uid)
        if not client or uid != row["user_id"]:
            return "skipped"
        if kind.startswith("remind"):
            if (
                not client["reminders_enabled"]
                or row["start_at"] <= now
                or (kind == "remind24" and row["start_at"] <= now + 7200)
            ):
                return "obsolete"
            if kind == "remind24":
                buttons = [
                    [(t.ATTEND, "!attend:" + ref), (t.CANCEL, "!ask:" + ref)],
                    [(t.MOVE, "!move:" + ref)],
                ]
            else:
                buttons = [[(t.ROUTE, t.MAP)]]
        elif kind == "review":
            buttons = [[(t.RATE, "!rate:" + ref)]]
        else:
            buttons = [[(t.VIEW, "!view:" + ref)]]
    text = t.EVENTS[kind.removeprefix("staff_")] + "\n" + detail(cfg, row, staff)
    return await deliver(bot, uid, text, buttons)


async def send_due(bot: Bot, cfg: Settings) -> None:
    async with connect(cfg) as db:
        now = int(time())
        jobs = await db.all(
            "SELECT * FROM notifications WHERE status='waiting' AND scheduled_at<=? ORDER BY scheduled_at,id LIMIT 100",
            now,
        )
        for job in jobs:
            result = await notify(bot, cfg, db, job, int(time()))
            retry = result == "failed" and job["attempts"] < 4
            await db.run(
                """UPDATE notifications SET status=?,sent_at=?,attempts=attempts+1,scheduled_at=?
                WHERE id=? AND status='waiting'""",
                "waiting" if retry else result,
                int(time()) if result == "delivered" else None,
                int(time()) + 60 if retry else job["scheduled_at"],
                job["id"],
            )
            if result == "skipped":
                await db.run("UPDATE users SET is_reachable=0 WHERE id=?", job["recipient_id"])


async def waitlist(bot: Bot, cfg: Settings) -> None:
    now = int(time())
    today = str(datetime.fromtimestamp(now, cfg.zone).date())
    async with connect(cfg) as db:
        await db.run(
            "UPDATE waitlist SET status='expired' WHERE requested_date<? AND status='waiting'",
            today,
        )
        entries = await db.all("""SELECT w.*,s.name FROM waitlist w JOIN services s ON s.id=w.service_id
        JOIN users u ON u.id=w.user_id WHERE w.status='waiting' AND u.is_blocked=0 AND u.is_reachable=1 ORDER BY w.id""")
        cache = {}
        for r in entries:
            key = (r["service_id"], r["barber_id"] or 0)
            if key not in cache:
                cache[key] = await availability(db, cfg, *key, now)
            if cache[key].get(r["requested_date"]):
                result = await deliver(
                    bot,
                    r["user_id"],
                    t.OPENING.format(r["requested_date"], escape(r["name"])),
                    [[(t.BOOK, f"!again:{r['service_id']}")]],
                )
                if result != "failed":
                    await db.run("UPDATE waitlist SET status=? WHERE id=?", result, r["id"])


async def morning(bot: Bot, cfg: Settings) -> None:
    day = datetime.now(cfg.zone).date()
    async with connect(cfg) as db:
        rows = await db.all(
            """SELECT * FROM bookings WHERE start_at>=? AND start_at<? AND status IN ('pending','confirmed') ORDER BY start_at""",
            local(day, "00:00", cfg.zone),
            local(day + timedelta(days=1), "00:00", cfg.zone),
        )
        staff = await db.all("SELECT id,telegram_id FROM barbers WHERE telegram_id IS NOT NULL")
        recipients = {r["telegram_id"]: r["id"] for r in staff}
        recipients.update(dict.fromkeys(cfg.admins))
        for uid, bid in recipients.items():
            lines = [
                f"{datetime.fromtimestamp(r['start_at'], cfg.zone):%H:%M} · {escape(r['barber_name'])} · {escape(r['client_name'])} · {escape(r['service_name'])}"
                for r in rows
                if bid is None or r["barber_id"] == bid
            ]
            for i in range(0, max(len(lines), 1), 10):
                await deliver(bot, uid, t.MORNING.format("\n".join(lines[i : i + 10]) or t.EMPTY))
