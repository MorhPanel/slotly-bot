import re
from datetime import date, datetime, timedelta
from html import escape

from bot import texts as t
from bot.database.connection import add_barber, connect
from bot.handlers.context import Screen, pages
from bot.keyboards.user import nav
from bot.services.availability import local
from bot.services.booking import Forbidden


async def catalog(c: Screen, kind: str, page: int) -> None:
    services = kind == "services"
    items = await c.db.all(
        "SELECT * FROM services ORDER BY id LIMIT 11 OFFSET ?"
        if services
        else "SELECT * FROM barbers ORDER BY id LIMIT 11 OFFSET ?",
        page * 10,
    )
    rows = [
        [(("✓ " if x["is_active"] else "– ") + x["name"], f"admin:item:{kind}:{x['id']}")]
        for x in items[:10]
    ]
    await c.show(
        t.ADMIN,
        rows
        + pages("admin:" + kind, page, len(items) > 10)
        + [[(t.ADD, "admin:prompt:" + kind)]]
        + nav("admin"),
    )


async def item(c: Screen, kind: str, key: int) -> None:
    service = kind == "services"
    row = await c.db.one(
        "SELECT * FROM services WHERE id=?" if service else "SELECT * FROM barbers WHERE id=?", key
    )
    if not row:
        raise Forbidden
    text = (
        t.service(row["name"], row["duration_minutes"], row["price_cents"])
        if service
        else row["name"]
    )
    buttons = [
        [
            (t.UPDATE, f"admin:prompt:{kind}:{key}"),
            (t.DISABLE if row["is_active"] else t.ENABLE, f"admin:toggle:{kind}:{key}"),
        ]
    ]
    if not service:
        buttons.extend(
            [
                [(t.SKILLS, f"admin:skills:{key}"), (t.ALL_BOOKINGS, f"admin:list:b{key}")],
                [(t.HOURS, f"admin:prompt:hours:{key}"), (t.BREAK, f"admin:prompt:break:{key}")],
                [(t.CLOSE, f"admin:prompt:block:{key}"), (t.BLOCKS, f"admin:blocks:{key}")],
            ]
        )
        schedule = await c.db.all(
            """SELECT h.*,b.start_time AS start_break,b.end_time AS end_break FROM working_hours h
            LEFT JOIN breaks b USING(barber_id,weekday) WHERE h.barber_id=? ORDER BY h.weekday""",
            key,
        )
        for r in schedule:
            span = f"{r['start_time']}–{r['end_time']}" if r["is_working"] else t.OFF
            if r["start_break"] and r["is_working"]:
                span += f" ({r['start_break']}–{r['end_break']})"
            text += f"\n{t.DAY_NAMES[r['weekday']]} · {span}"
    await c.show(t.MEMBER.format(key, escape(text), ""), buttons + nav("admin:" + kind))


async def edit(c: Screen, kind: str, key: int) -> None:
    raw = c.text
    if kind in ("services", "barbers"):
        label = raw
        if kind == "services":
            label, minutes, price = map(str.strip, raw.split("|"))
            if not re.fullmatch(r"\d{1,6}(?:\.\d{1,2})?", price) or not 1 <= int(minutes) <= 720:
                raise ValueError
            cents = round(float(price) * 100)
        if not 1 <= len(label) <= 50 or "\n" in label:
            raise ValueError
        async with connect(c.cfg, True) as db:
            if kind == "services":
                if key:
                    await db.run(
                        "UPDATE services SET name=?,duration_minutes=?,price_cents=? WHERE id=?",
                        label,
                        int(minutes),
                        cents,
                        key,
                    )
                else:
                    key = await db.run(
                        "INSERT INTO services(name,duration_minutes,price_cents) VALUES(?,?,?)",
                        label,
                        int(minutes),
                        cents,
                    )
            elif key:
                await db.run("UPDATE barbers SET name=? WHERE id=?", label, key)
            else:
                key = await add_barber(db, label)
        return await item(c, kind, key)
    if kind == "block":
        day, *clocks = raw.split()
        when = date.fromisoformat(day)
        if clocks:
            start, end = [local(when, clock, c.cfg.zone) for clock in clocks]
        else:
            start = local(when, "00:00", c.cfg.zone)
            end = local(when + timedelta(days=1), "00:00", c.cfg.zone)
        if start >= end:
            raise ValueError
        async with connect(c.cfg, True) as db:
            conflict = await db.one(
                """SELECT id FROM bookings WHERE barber_id=? AND status IN ('pending','confirmed')
                AND start_at<? AND end_at+buffer_minutes*60>?""",
                key,
                end,
                start,
            )
            if not conflict:
                await db.run(
                    "INSERT INTO blocked_slots(barber_id,start_at,end_at,created_by) VALUES(?,?,?,?)",
                    key,
                    start,
                    end,
                    c.uid,
                )
        if conflict:
            return await c.show(t.CONFLICT, nav(f"admin:item:barbers:{key}"))
    elif kind in ("hours", "break"):
        day, *span = raw.split()
        weekday = t.DAY_NAMES.index(day.title())
        off = span == ["off"]
        if not off:
            begin, finish = [datetime.strptime(x, "%H:%M").strftime("%H:%M") for x in span]
            if begin >= finish:
                raise ValueError
        async with connect(c.cfg, True) as db:
            if kind == "break":
                await db.run("DELETE FROM breaks WHERE barber_id=? AND weekday=?", key, weekday)
                if not off:
                    await db.run("INSERT INTO breaks VALUES(?,?,?,?)", key, weekday, begin, finish)
            elif off:
                await db.run(
                    "UPDATE working_hours SET is_working=0 WHERE barber_id=? AND weekday=?",
                    key,
                    weekday,
                )
            else:
                await db.run(
                    "UPDATE working_hours SET start_time=?,end_time=?,is_working=1 WHERE barber_id=? AND weekday=?",
                    begin,
                    finish,
                    key,
                    weekday,
                )
    else:
        raise Forbidden
    await item(c, "barbers", key)


async def schedule(c: Screen, op: str, args: list[str]) -> None:
    if op in ("services", "barbers"):
        return await catalog(c, op, int(args[0]) if args else 0)
    if op in ("toggle", "item"):
        kind, key = args[0], int(args[1])
        if op == "toggle":
            await c.db.run(
                "UPDATE services SET is_active=1-is_active WHERE id=?"
                if kind == "services"
                else "UPDATE barbers SET is_active=1-is_active WHERE id=?",
                key,
            )
        return await item(c, kind, key)
    bid = int(args[0])
    back = f"admin:item:barbers:{bid}"
    if op == "skill":
        sid = int(args[1])
        async with connect(c.cfg, True) as db:
            if await db.one(
                "SELECT * FROM barber_services WHERE barber_id=? AND service_id=?", bid, sid
            ):
                await db.run(
                    "DELETE FROM barber_services WHERE barber_id=? AND service_id=?", bid, sid
                )
            else:
                await db.run("INSERT INTO barber_services VALUES(?,?)", bid, sid)
        op = "skills"
        args = [args[0], args[2]]
    if op == "delete":
        await c.db.run("DELETE FROM blocked_slots WHERE barber_id=? AND id=?", bid, int(args[1]))
        op, args = "blocks", [args[0]]
    page = int(args[1]) if len(args) > 1 else 0
    if op == "skills":
        services = await c.db.all(
            """SELECT s.*,b.barber_id FROM services s LEFT JOIN barber_services b ON s.id=b.service_id AND b.barber_id=?
        ORDER BY s.id LIMIT 11 OFFSET ?""",
            bid,
            page * 10,
        )
        rows = [
            [
                (
                    ("✓ " if s["barber_id"] else "– ") + s["name"],
                    f"admin:skill:{bid}:{s['id']}:{page}",
                )
            ]
            for s in services[:10]
        ]
    elif op == "blocks":
        services = await c.db.all(
            "SELECT * FROM blocked_slots WHERE barber_id=? ORDER BY start_at DESC LIMIT 11 OFFSET ?",
            bid,
            page * 10,
        )
        rows = [
            [
                (
                    f"{t.DELETE} · {c.when(s['start_at'])} – {c.when(s['end_at'])}",
                    f"admin:delete:{bid}:{s['id']}",
                )
            ]
            for s in services[:10]
        ]
    else:
        raise Forbidden
    await c.show(
        t.ADMIN if rows else t.EMPTY,
        rows + pages(f"admin:{op}:{bid}", page, len(services) > 10) + nav(back),
    )
