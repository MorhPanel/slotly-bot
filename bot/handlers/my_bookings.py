from time import time

from aiogram.types import BufferedInputFile

from bot import texts as t
from bot.database.connection import Record
from bot.handlers.booking import booking
from bot.handlers.context import Screen, detail, pages
from bot.keyboards.user import Rows, nav
from bot.services.booking import Forbidden, change, editable, get_booking
from bot.utils.calendar import calendar_file


async def show_booking(c: Screen, row: Record, admin: bool = False) -> None:
    c.data.clear()
    now = int(time())
    ref = f"{row['id']}:{row['revision']}"
    rows: Rows = []
    prefix = "a" if admin else ""
    text = detail(c.cfg, row, admin)
    if editable(row, c.cfg, admin, now):
        rows.append([(t.MOVE, prefix + "move:" + ref), (t.REMOVE, prefix + "ask:" + ref)])
    elif row["start_at"] > now and row["status"] in ("confirmed", "pending"):
        text += "\n" + t.LATE
        rows += t.LINKS
    if admin:
        if row["status"] == "pending" and row["start_at"] > now:
            rows.append(
                [
                    (t.APPROVE, "adecide:" + ref + ":confirmed"),
                    (t.DECLINE, "adecide:" + ref + ":declined"),
                ]
            )
        if row["status"] == "confirmed" and row["start_at"] <= now:
            rows.append([(t.ABSENT, "adecide:" + ref + ":no_show")])
            if row["end_at"] <= now:
                rows.append([(t.DONE, "adecide:" + ref + ":completed")])
    else:
        if row["status"] == "confirmed" and row["start_at"] > now:
            rows.append([(t.ICS, "ics:" + ref)])
        if row["status"] == "completed" and not await c.db.one(
            "SELECT id FROM reviews WHERE booking_id=?", row["id"]
        ):
            rows.append([(t.RATE, "rate:" + ref)])
        if row["end_at"] <= now or row["status"] in ("cancelled", "declined"):
            rows.append([(t.REPEAT, f"again:{row['service_id']}")])
    await c.show(text, rows + nav("admin" if admin else "mine") + [[(t.MAIN, "home")]])


OPERATIONS = {
    "mine",
    "future",
    "history",
    "view",
    "move",
    "ask",
    "ics",
    "decide",
    "aview",
    "amove",
    "aask",
    "adecide",
    "attend",
    "again",
}


async def manage(c: Screen, action: str) -> None:
    op, *parts = action.split(":")
    if op == "mine":
        c.data.clear()
        return await c.show(
            t.MINE,
            [[(t.UPCOMING, "future:0"), (t.HISTORY, "history:0")], [(t.WAIT, "wait")]] + nav(),
        )
    if op == "again":
        c.data.clear()
        return await booking(c, "service:" + parts[0])
    if op in ("future", "history"):
        page = int(parts[0])
        future = op == "future"
        rows = await c.db.all(
            """SELECT * FROM bookings WHERE user_id=? AND (end_at>? AND status IN ('confirmed','pending'))=?
        ORDER BY CASE WHEN ? THEN start_at ELSE -start_at END LIMIT 9 OFFSET ?""",
            c.uid,
            int(time()),
            future,
            future,
            page * 8,
        )
        buttons = [
            [
                (
                    f"{c.when(r['start_at'])} · {r['service_name']} · {r['barber_name']}",
                    f"view:{r['id']}",
                )
            ]
            for r in rows[:8]
        ]
        return await c.show(
            (t.UPCOMING if future else t.HISTORY) if rows else t.EMPTY,
            buttons + pages(op, page, len(rows) > 8) + nav("mine"),
        )
    admin = op in ("aview", "amove", "aask", "adecide")
    if admin and not c.admin:
        raise Forbidden
    bid = int(parts[0])
    row = await get_booking(c.db, c.uid, bid, admin)
    if len(parts) > 1 and row["revision"] != int(parts[1]):
        raise Forbidden
    if op in ("view", "aview"):
        return await show_booking(c, row, admin)
    if op == "ics" and row["status"] == "confirmed":
        await c.message.answer_document(
            BufferedInputFile(calendar_file(row), filename="slotly.ics")
        )
        return
    if op == "attend" and row["status"] == "confirmed" and row["start_at"] > time():
        await c.db.run(
            "UPDATE bookings SET attendance_confirmed=1 WHERE id=? AND revision=? AND status='confirmed'",
            bid,
            row["revision"],
        )
        return await c.show(t.THANKS)
    if not editable(row, c.cfg, admin, int(time())):
        return await c.show(t.LATE, t.LINKS + nav())
    prefix = "a" if admin else ""
    back = prefix + f"view:{bid}"
    if op in ("move", "amove"):
        c.data.clear()
        c.data.update(
            move=bid,
            revision=row["revision"],
            manual=admin,
            return_to=back,
            old_start=row["start_at"],
            sid=row["service_id"],
            bid=row["barber_id"],
            service=row["service_name"],
            price=row["price_cents"],
            duration=(row["end_at"] - row["start_at"]) // 60,
            name=row["client_name"],
            phone=row["client_phone"],
            note=row["comment"],
        )
        return await booking(c, "dates")
    if op in ("ask", "aask"):
        return await c.show(
            t.SURE, [[(t.YES, prefix + f"decide:{bid}:{row['revision']}:cancelled")]] + nav(back)
        )
    if op in ("decide", "adecide"):
        updated = await change(c.cfg, c.uid, bid, row["revision"], parts[2], admin)
        return await show_booking(c, updated, admin)
    raise Forbidden
