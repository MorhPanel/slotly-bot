from datetime import datetime
from html import escape
from time import time

from bot import texts as t
from bot.handlers.context import Screen, pages
from bot.keyboards.calendar import calendar, times
from bot.keyboards.user import nav
from bot.services.availability import availability
from bot.services.booking import Forbidden, Unavailable, reserve
from bot.states.flow import Flow
from bot.utils.validators import name, phone


async def profile(c: Screen) -> None:
    user = await c.db.one("SELECT * FROM users WHERE id=?", c.uid)
    count = await c.db.one("SELECT COUNT(*) n FROM bookings WHERE user_id=?", c.uid)
    c.data.clear()
    await c.show(
        t.PROF.format(
            escape(user["full_name"] or user["first_name"]),
            user["phone"] or "—",
            count["n"],
            datetime.fromtimestamp(user["created_at"], c.cfg.zone).strftime(t.MONTH),
        ),
        [
            [(t.EDIT_NAME, "editname"), (t.EDIT_PHONE, "editphone")],
            [(t.REMIND[user["reminders_enabled"]], "toggle")],
        ]
        + nav(),
    )


async def booking(c: Screen, action: str) -> None:
    d = c.data
    op, _, arg = action.partition(":")
    manual = d.get("manual", False)
    if op in ("profile", "toggle"):
        if op == "toggle":
            await c.db.run(
                "UPDATE users SET reminders_enabled=1-reminders_enabled WHERE id=?", c.uid
            )
        return await profile(c)
    if op in ("editname", "editphone"):
        d.clear()
        d["profile"] = True
        op = op[4:]
    if op in ("book", "services", "manual"):
        if op == "manual" and not c.admin:
            raise Forbidden
        d.clear()
        d["manual"] = op == "manual"
        if arg and op == "manual":
            d["client"] = int(arg)
        return await booking(c, "catalog:0" if op != "services" else "prices:0")
    if op in ("catalog", "prices"):
        page = int(arg)
        services = await c.db.all(
            "SELECT * FROM services WHERE is_active=1 ORDER BY id LIMIT 11 OFFSET ?", page * 10
        )
        rows = [
            [(t.service(s["name"], s["duration_minutes"], s["price_cents"]), f"service:{s['id']}")]
            for s in services[:10]
        ]
        await c.show(
            (t.CHOOSE if op == "catalog" else t.PRICES) if services else t.NO_SERVICES,
            rows
            + pages(op, page, len(services) > 10)
            + nav("admin" if manual else "home", op == "catalog"),
        )
        return
    if op == "service":
        service = await c.db.one("SELECT * FROM services WHERE id=? AND is_active=1", int(arg))
        if not service:
            raise Forbidden
        d.update(
            sid=service["id"],
            service=service["name"],
            duration=service["duration_minutes"],
            price=service["price_cents"],
        )
        staff = await c.db.all(
            "SELECT b.* FROM barbers b JOIN barber_services s ON b.id=s.barber_id WHERE s.service_id=? AND b.is_active=1",
            d["sid"],
        )
        rows = [[(t.ANY, "barber:0")]] if staff else []
        rows.extend([[(b["name"], f"barber:{b['id']}")] for b in staff])
        await c.show(t.BARBER if staff else t.NO_SERVICES, rows + nav("catalog:0", True))
        return
    if op == "barber":
        d["bid"] = int(arg)
        op, arg = "dates", ""
    if op in ("dates", "day", "time", "join", "slots"):
        if op == "day":
            d["day"] = arg
        grid = await availability(
            c.db,
            c.cfg,
            d["sid"],
            d["bid"],
            int(time()),
            d.get("move", 0),
            "" if op == "dates" else d["day"],
            d["duration"],
        )
        if not grid:
            return await c.show(t.NO_SLOT, nav("book"))
        if d.get("move"):
            for options in grid.values():
                options.pop(d["old_start"], None)
        if op == "dates":
            back = d.get("return_to", f"service:{d['sid']}")
            return await c.show(
                t.DATE.format(c.cfg.zone.key), calendar(grid, arg) + nav(back, True)
            )
        slots = grid[d["day"]]
        back = "dates:" + d["day"][:7]
        if not slots:
            if op == "join" and not manual and not d.get("move"):
                await c.db.run(
                    """INSERT INTO waitlist(user_id,service_id,barber_id,requested_date)
                    SELECT ?,?,?,? WHERE NOT EXISTS(SELECT 1 FROM waitlist WHERE user_id=? AND service_id=?
                    AND barber_id IS ? AND requested_date=? AND status='waiting')""",
                    *((c.uid, d["sid"], d["bid"] or None, d["day"]) * 2),
                )
                return await c.show(t.SAVED, [[(t.WAIT, "wait")]] + nav())
            rows = [] if manual or d.get("move") else [[(t.JOIN, "join")]]
            return await c.show(t.FULL if rows else t.NO_SLOT, rows + nav(back, True))
        if op != "time" or int(arg) not in slots:
            offset = int(arg) * 80 if op == "slots" else 0
            title = t.TIME.format(d["day"], c.cfg.zone.key) if op in ("day", "slots") else t.NO_SLOT
            return await c.show(
                title,
                times(c.cfg, list(slots)[offset : offset + 80])
                + pages("slots", offset // 80, len(slots) > offset + 80)
                + nav(back, True),
            )
        d["start"] = int(arg)
        d["barber"] = (await c.db.one("SELECT name FROM barbers WHERE id=?", slots[d["start"]][0]))[
            "name"
        ]
        if d.get("move"):
            return await booking(c, "summary")
        if not manual:
            d.setdefault("name", c.user["full_name"])
            d.setdefault("phone", c.user["phone"])
        d["saved"] = bool(d.get("name") and d.get("phone"))
        op = "note" if d["saved"] else "name"
    if op == "input":
        if c.step == Flow.name.state:
            if not name(c.text):
                return await c.show(t.BAD_NAME, nav(d["back"], True), Flow.name)
            d["name"] = name(c.text)
            if d.get("profile"):
                await c.db.run("UPDATE users SET full_name=? WHERE id=?", d["name"], c.uid)
                return await profile(c)
            d["saved"] = False
            op = "phone"
        elif c.step == Flow.phone.state:
            contact = c.message.contact
            number = (
                "+" + contact.phone_number.lstrip("+")
                if contact and contact.user_id == c.uid and not manual
                else c.text
            )
            if not phone(number):
                return await c.show(t.BAD_PHONE, nav(d["back"], True), Flow.phone)
            d["phone"] = phone(number)
            if not manual:
                await c.remove_keyboard()
            if d.get("profile"):
                await c.db.run("UPDATE users SET phone=? WHERE id=?", d["phone"], c.uid)
                return await profile(c)
            op = "note"
        elif c.step == Flow.note.state:
            if not c.text or len(c.text) > 300:
                return await c.show(
                    t.BAD_NOTE, [[(t.SKIP, "skip")]] + nav(d["back"], True), Flow.note
                )
            d["note"] = c.text
            op = "summary"
        else:
            return await c.show(t.UNKNOWN, t.MENU)
    if op in ("name", "phone", "note"):
        back = "day:" + d.get("day", "")
        if d.get("profile"):
            back = "profile"
        elif op == "phone":
            back = "name"
        elif op == "note" and not d["saved"]:
            back = "phone"
        d["back"] = back
        if op == "phone" and not manual:
            await c.share()
        rows = [[(t.SKIP, "skip")]] if op == "note" else []
        text, step = {
            "name": (t.NAME, Flow.name),
            "phone": (t.NUMBER, Flow.phone),
            "note": (t.NOTE, Flow.note),
        }[op]
        return await c.show(text, rows + nav(back, True), step)
    if op in ("skip", "summary"):
        if op == "skip":
            d["note"] = ""
        text = t.REVIEW.format(
            escape(d["service"]),
            escape(d["barber"]),
            d["price"] / 100,
            c.when(d["start"]),
            escape(t.ADDRESS),
            escape(d["name"]),
            d["phone"],
            escape(d.get("note", "")),
        )
        rows = [[(t.CONFIRM, "save")]]
        if not d.get("move"):
            rows.append([(t.EDIT, "name")])
        return await c.show(
            text, rows + nav("day:" + d["day"] if d.get("move") else "note", True), Flow.confirm
        )
    if op == "save" and c.step == Flow.confirm.state:
        try:
            row = await reserve(c.cfg, c.uid, d)
        except Unavailable:
            return await c.show(
                t.NO_SLOT, [[(t.RETRY, "dates")]] + nav(d.get("return_to", "catalog:0"), True)
            )
        d.clear()
        from bot.handlers.my_bookings import show_booking

        return await show_booking(c, row, manual)
    raise Forbidden
