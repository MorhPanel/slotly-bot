import asyncio
from datetime import date, datetime, timedelta
from html import escape

from aiogram.types import BufferedInputFile

from bot import texts as t
from bot.handlers.admin.schedule import edit, schedule
from bot.handlers.context import Screen, pages
from bot.keyboards.user import nav
from bot.services.availability import local
from bot.services.booking import Forbidden
from bot.services.broadcast import broadcast
from bot.services.export import export_csv
from bot.states.flow import Flow

jobs: set[asyncio.Task] = set()


def bounds(c: Screen, day: date) -> tuple[int, int]:
    return local(day, "00:00", c.cfg.zone), local(day + timedelta(days=1), "00:00", c.cfg.zone)


async def stats(c: Screen, period: str, page: int) -> None:
    today = datetime.now(c.cfg.zone).date()
    start, end = bounds(c, today)
    week = bounds(c, today - timedelta(days=6))[0]
    since = {"all": 0, "today": start, "week": week}[period]
    total = await c.db.one(
        """SELECT (SELECT COUNT(*) FROM users) users,COUNT(*) n,
         COUNT(CASE WHEN created_at>=? THEN 1 END) today,COUNT(CASE WHEN created_at>=? THEN 1 END) week FROM bookings""",
        start,
        week,
    )
    data = await c.db.one(
        """SELECT COUNT(*) n,COUNT(CASE WHEN status='cancelled' THEN 1 END) cancelled,
        COALESCE(SUM(CASE WHEN status='completed' THEN price_cents END),0) revenue FROM bookings WHERE created_at>=?""",
        since,
    )
    popular = await c.db.one(
        """SELECT service_name FROM bookings WHERE created_at>=? AND status IN ('confirmed','completed')
        GROUP BY service_name ORDER BY COUNT(*) DESC LIMIT 1""",
        since,
    )
    staff = await c.db.all(
        """SELECT b.name,COUNT(a.id) n, SUM(a.end_at-a.start_at) seconds FROM barbers b
        LEFT JOIN bookings a ON a.barber_id=b.id AND a.status IN ('confirmed','completed') AND a.start_at>=? AND a.start_at<?
        GROUP BY b.id ORDER BY b.id LIMIT 6 OFFSET ?""",
        since,
        end if since else 2**62,
        page * 5,
    )
    text = t.STATS.format(
        total["users"],
        data["n"],
        total["today"],
        total["week"],
        total["n"],
        data["cancelled"],
        data["revenue"] / 100,
        escape(popular.get("service_name", "—")),
    )
    text += "\n" + "\n".join(
        t.WORKLOAD.format(escape(s["name"]), s["n"], round((s["seconds"] or 0) / 3600, 1))
        for s in staff[:5]
    )
    await c.show(
        text,
        [
            [
                (t.TODAY, "admin:stats:today"),
                (t.WEEKLY, "admin:stats:week"),
                (t.ALL, "admin:stats:all"),
            ]
        ]
        + pages("admin:stats:" + period, page, len(staff) > 5)
        + nav("admin"),
    )


async def listing(c: Screen, mode: str, page: int) -> None:
    start, end = 0, 2**62
    if mode.startswith("d"):
        start, end = bounds(c, date.fromisoformat(mode[1:]))
    rows = await c.db.all(
        """SELECT * FROM bookings WHERE start_at>=? AND start_at<? AND (?=0 OR user_id=?)
       AND (?=0 OR barber_id=?) AND (?='' OR status=?) ORDER BY CASE WHEN ? THEN start_at ELSE -id END LIMIT 9 OFFSET ?""",
        start,
        end,
        *([int(mode[1:]) if mode.startswith("u") else 0] * 2),
        *([int(mode[1:]) if mode.startswith("b") else 0] * 2),
        *([mode if mode in ("pending", "confirmed") else ""] * 2),
        bool(start),
        page * 8,
    )
    buttons = [
        [
            (
                f"#{r['id']} {c.when(r['start_at'])} · {r['barber_name']} · {t.STATUS[r['status']]}",
                f"aview:{r['id']}",
            )
        ]
        for r in rows[:8]
    ]
    await c.show(
        t.ADMIN if rows else t.EMPTY,
        buttons + pages("admin:list:" + mode, page, len(rows) > 8) + nav("admin:bookings"),
    )


async def client(c: Screen, uid: int) -> None:
    user = await c.db.one(
        """SELECT u.*,(SELECT COUNT(*) FROM bookings WHERE user_id=u.id AND status='no_show') missed FROM users u WHERE u.id=?""",
        uid,
    )
    if not user:
        return await c.show(t.NOT_FOUND, nav("admin:clients"))
    buttons = [[(t.HISTORY, f"admin:list:u{uid}"), (t.MANUAL, f"manual:{uid}")]]
    if uid not in c.cfg.admins:
        buttons.append([(t.UNBLOCK if user["is_blocked"] else t.BLOCK, f"admin:restrict:{uid}")])
    await c.show(
        t.CLIENT.format(
            escape(user["full_name"] or user["first_name"]),
            uid,
            user["phone"] or "—",
            user["missed"],
        ),
        buttons + nav("admin:clients"),
    )


async def prompt(c: Screen, kind: str, key: int = 0, error: str = "") -> None:
    c.data.clear()
    c.data.update(kind=kind, key=key)
    back = "admin"
    if kind in ("hours", "break", "block", "barbers", "services"):
        entity = "services" if kind == "services" else "barbers"
        back = f"admin:item:{entity}:{key}" if key else "admin:" + entity
    await c.show(
        error + t.PROMPTS[kind],
        nav(back, True),
        Flow.broadcast if kind == "broadcast" else Flow.admin,
    )


async def receive(c: Screen) -> None:
    kind, key = c.data["kind"], c.data["key"]
    try:
        if kind == "search":
            return await client(c, int(c.text))
        if kind == "date":
            return await listing(c, "d" + date.fromisoformat(c.text).isoformat(), 0)
        if kind == "export":
            first, last = map(date.fromisoformat, c.text.split())
            if last < first:
                raise ValueError
            raw = await export_csv(c.db, c.cfg, bounds(c, first)[0], bounds(c, last)[1])
            await c.message.answer_document(BufferedInputFile(raw, filename="bookings.csv"))
            return await c.show(t.ADMIN, t.ADMIN_MENU)
        if kind == "broadcast":
            photo = c.message.photo[-1].file_id if c.message.photo else None
            text = (c.message.caption or "") if photo else c.text
            if not photo and not text:
                raise ValueError
            if len(text) > (1024 if photo else 4096):
                return await prompt(c, kind, key, t.LIMIT + "\n")
            c.data.update(photo=photo, body=escape(text))
            if photo:
                await c.message.answer_photo(photo, caption=escape(text))
            else:
                await c.message.answer(escape(text))
            return await c.show(
                t.PREVIEW, [[(t.SEND, "admin:send")]] + nav("admin:broadcast", True), Flow.confirm
            )
        await edit(c, kind, key)
    except (ValueError, OverflowError):
        await prompt(c, kind, key, t.INVALID + "\n")


async def dashboard(c: Screen, action: str) -> None:
    if not c.admin:
        return await c.show(t.DENIED)
    if action == "input":
        return await receive(c)
    _, *parts = action.split(":")
    if not parts:
        c.data.clear()
        return await c.show(t.ADMIN, t.ADMIN_MENU)
    op, *args = parts
    if op == "stats":
        return await stats(c, args[0] if args else "all", int(args[1]) if len(args) > 1 else 0)
    if op == "bookings":
        today = datetime.now(c.cfg.zone).date()
        return await c.show(
            t.ADMIN,
            [
                [(t.NEW, "manual"), (t.ALL_BOOKINGS, "admin:list:all")],
                [
                    (t.TODAY, "admin:list:d" + str(today)),
                    (t.TOMORROW, "admin:list:d" + str(today + timedelta(days=1))),
                ],
                [(t.STATUS[x], "admin:list:" + x) for x in ("pending", "confirmed")],
                [(t.SELECT_DATE, "admin:prompt:date")],
            ]
            + nav("admin"),
        )
    if op == "list":
        return await listing(c, args[0], int(args[1]) if len(args) > 1 else 0)
    if op in ("clients", "missed"):
        page = int(args[0]) if args else 0
        users = await c.db.all(
            """SELECT u.id,COALESCE(u.full_name,u.first_name) name,COUNT(b.id) n FROM users u LEFT JOIN bookings b ON b.user_id=u.id AND b.status='no_show'
            GROUP BY u.id HAVING COUNT(b.id)>=? ORDER BY n DESC,u.id LIMIT 9 OFFSET ?""",
            2 if op == "missed" else 0,
            page * 8,
        )
        buttons = [[(t.SEARCH, "admin:prompt:search"), (t.MISSED, "admin:missed")]] + [
            [(f"{u['name']} · {u['id']}", f"admin:client:{u['id']}")] for u in users[:8]
        ]
        return await c.show(
            t.ADMIN if users else t.EMPTY,
            buttons + pages("admin:" + op, page, len(users) > 8) + nav("admin"),
        )
    if op in ("client", "restrict"):
        uid = int(args[0])
        if op == "restrict" and uid not in c.cfg.admins:
            await c.db.run("UPDATE users SET is_blocked=1-is_blocked WHERE id=?", uid)
        return await client(c, uid)
    if op in ("broadcast", "export"):
        return await prompt(c, op)
    if op == "prompt":
        return await prompt(c, args[0], int(args[1]) if len(args) > 1 else 0)
    if op == "send":
        if c.step != Flow.confirm.state or c.data.get("kind") != "broadcast":
            raise Forbidden
        job = await c.db.run(
            "INSERT INTO broadcasts(admin_id,text,photo_id,status) VALUES(?,?,?,'sending')",
            c.uid,
            c.data["body"],
            c.data["photo"],
        )
        c.data.clear()
        task = asyncio.create_task(broadcast(c.message.bot, c.cfg, job))
        jobs.add(task)
        task.add_done_callback(jobs.discard)
        return await c.show(t.SENDING, nav("admin"))
    if op in ("reviews", "waitlist"):
        page = int(args[0]) if args else 0
        if op == "reviews":
            rows = await c.db.all(
                "SELECT * FROM reviews ORDER BY id DESC LIMIT 4 OFFSET ?", page * 3
            )
            lines = [
                f"#{r['booking_id']} · {r['rating']}/5 · {escape(r['comment'] or '')}"
                for r in rows[:3]
            ]
        else:
            rows = await c.db.all(
                """SELECT w.*,s.name FROM waitlist w JOIN services s ON w.service_id=s.id
                WHERE w.status='waiting' ORDER BY requested_date LIMIT 4 OFFSET ?""",
                page * 3,
            )
            lines = [
                f"{r['requested_date']} · {escape(r['name'])} · {r['user_id']}" for r in rows[:3]
            ]
        return await c.show(
            "\n".join(lines) or t.EMPTY, pages("admin:" + op, page, len(rows) > 3) + nav("admin")
        )
    await schedule(c, op, args)
