from bot import texts as t
from bot.handlers.context import Screen, pages
from bot.keyboards.user import nav
from bot.services.booking import Forbidden, get_booking
from bot.states.flow import Flow


async def extras(c: Screen, action: str) -> None:
    op, *args = action.split(":")
    if op in ("wait", "leave"):
        if op == "leave":
            await c.db.run(
                "UPDATE waitlist SET status='left' WHERE id=? AND user_id=? AND status='waiting'",
                int(args[0]),
                c.uid,
            )
        page = int(args[0]) if op == "wait" and args else 0
        rows = await c.db.all(
            """SELECT w.*,s.name FROM waitlist w JOIN services s ON s.id=w.service_id
            WHERE user_id=? AND status='waiting' ORDER BY requested_date LIMIT 9 OFFSET ?""",
            c.uid,
            page * 8,
        )
        buttons = [
            [(f"{t.LEAVE} · {r['requested_date']} · {r['name']}", f"leave:{r['id']}")]
            for r in rows[:8]
        ]
        return await c.show(
            t.WAIT if rows else t.EMPTY, buttons + pages("wait", page, len(rows) > 8) + nav("mine")
        )
    if op == "rate":
        c.data.clear()
        c.data["booking"] = int(args[0])
    row = await get_booking(c.db, c.uid, c.data["booking"])
    if row["status"] != "completed" or await c.db.one(
        "SELECT id FROM reviews WHERE booking_id=?", row["id"]
    ):
        raise Forbidden
    if op == "rate":
        return await c.show(t.RATING, [[(str(x), f"stars:{x}") for x in range(1, 6)]] + nav("mine"))
    if op == "stars":
        c.data["stars"] = int(args[0])
        return await c.show(
            t.FEEDBACK, [[(t.SKIP, "nocomment")]] + nav(f"rate:{row['id']}", True), Flow.review
        )
    if c.step != Flow.review.state:
        raise Forbidden
    if op == "input" and not 1 <= len(c.text) <= 300:
        return await c.show(
            t.BAD_NOTE, [[(t.SKIP, "nocomment")]] + nav(f"rate:{row['id']}", True), Flow.review
        )
    await c.db.run(
        "INSERT OR IGNORE INTO reviews(booking_id,user_id,barber_id,rating,comment) VALUES(?,?,?,?,?)",
        row["id"],
        c.uid,
        row["barber_id"],
        c.data["stars"],
        c.text,
    )
    c.data.clear()
    await c.show(t.THANKS)
