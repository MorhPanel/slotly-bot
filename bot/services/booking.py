from datetime import datetime
from time import time

from bot.config import Settings
from bot.database.connection import Database, Record, connect
from bot.services.availability import availability
from bot.utils.validators import name, phone


class Unavailable(Exception):
    """The proposed booking no longer fits the schedule."""


class Forbidden(Exception):
    """The action is stale or the actor has no access."""


async def get_booking(db: Database, uid: int, booking_id: int, admin: bool = False) -> Record:
    row = await db.one(
        "SELECT * FROM bookings WHERE id=? AND (user_id=? OR ?)", booking_id, uid, admin
    )
    if not row:
        raise Forbidden
    return row


def editable(row: Record, cfg: Settings, admin: bool, now: int) -> bool:
    return row["status"] in ("pending", "confirmed") and (
        admin or row["start_at"] > now and row["start_at"] - now >= cfg.cutoff * 60
    )


async def schedule(db: Database, cfg: Settings, row: Record, event: str, now: int) -> None:
    await db.run(
        "UPDATE notifications SET status='obsolete' WHERE booking_id=? AND status='waiting'",
        row["id"],
    )

    async def add(recipient: int | None, kind: str, when: int) -> None:
        if recipient:
            await db.run(
                """INSERT OR IGNORE INTO notifications(booking_id,recipient_id,type,scheduled_at,revision)
                VALUES(?,?,?,?,?)""",
                row["id"],
                recipient,
                kind,
                when,
                row["revision"],
            )

    client = row["user_id"]
    member = await db.one("SELECT telegram_id FROM barbers WHERE id=?", row["barber_id"])
    for uid in {*cfg.admins, member.get("telegram_id")}:
        await add(uid, "staff_" + event, now)
    if client:
        await add(client, event, now)
        if row["status"] == "confirmed":
            for hours in (24, 2):
                when = row["start_at"] - hours * 3600
                if when > now:
                    await add(client, f"remind{hours}", when)
        if row["status"] == "completed":
            await add(client, "review", now + 60)


async def reserve(cfg: Settings, uid: int, data: Record) -> Record:
    admin = bool(data.get("manual"))
    if admin and uid not in cfg.admins:
        raise Forbidden
    async with connect(cfg, True) as db:
        now = int(time())
        move = data.get("move", 0)
        old = await get_booking(db, uid, move, admin) if move else {}
        if old and (not editable(old, cfg, admin, now) or old["revision"] != data["revision"]):
            raise Forbidden
        sid = old.get("service_id", data["sid"])
        bid = old.get("barber_id", data["bid"])
        start = data["start"]
        day = str(datetime.fromtimestamp(start, cfg.zone).date())
        service = await db.one("SELECT * FROM services WHERE id=? AND is_active=1", sid)
        if not service:
            raise Unavailable
        duration = (old["end_at"] - old["start_at"]) // 60 if old else service["duration_minutes"]
        if not old and (
            duration != data["duration"]
            or service["price_cents"] != data["price"]
            or service["name"] != data["service"]
        ):
            raise Unavailable
        grid = await availability(db, cfg, sid, bid, now, move, day, duration)
        choices = grid.get(day, {}).get(start, [])
        if not choices or (old and old["start_at"] == start):
            raise Unavailable
        barber = choices[0]
        end = start + 60 * duration
        client = old.get("user_id", data.get("client") if admin else uid)
        if client and await db.one(
            """SELECT id FROM bookings WHERE user_id=? AND id!=?
            AND status IN ('pending','confirmed') AND start_at<? AND end_at>?""",
            client,
            move,
            end,
            start,
        ):
            raise Unavailable
        status = "confirmed" if admin or cfg.auto else "pending"
        if move:
            booking_id = move
            await db.run(
                """UPDATE bookings SET start_at=?,end_at=?,status=?,attendance_confirmed=0,
            revision=revision+1,buffer_minutes=?,updated_at=? WHERE id=?""",
                start,
                end,
                status,
                cfg.buffer,
                now,
                move,
            )
        else:
            if not name(data["name"]) or not phone(data["phone"]):
                raise Forbidden
            staff = await db.one("SELECT name FROM barbers WHERE id=?", barber)
            booking_id = await db.run(
                """INSERT INTO bookings(user_id,barber_id,service_id,service_name,barber_name,
                client_name,client_phone,comment,start_at,end_at,buffer_minutes,price_cents,status,created_by)
                VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                client,
                barber,
                sid,
                service["name"],
                staff["name"],
                data["name"],
                data["phone"],
                data.get("note", ""),
                start,
                end,
                cfg.buffer,
                service["price_cents"],
                status,
                uid,
            )
            if not admin:
                await db.run(
                    "UPDATE users SET full_name=?,phone=? WHERE id=?",
                    data["name"],
                    data["phone"],
                    uid,
                )
        row = await get_booking(db, uid, booking_id, admin)
        await schedule(db, cfg, row, "moved" if move else "new", now)
        return row


async def change(
    cfg: Settings, uid: int, booking_id: int, revision: int, status: str, admin: bool
) -> Record:
    if admin and uid not in cfg.admins:
        raise Forbidden
    async with connect(cfg, True) as db:
        now = int(time())
        row = await get_booking(db, uid, booking_id, admin)
        if row["revision"] != revision or not editable(row, cfg, admin, now):
            raise Forbidden
        allowed = {"cancelled"}
        if admin:
            if row["status"] == "pending" and row["start_at"] > now:
                allowed.update(("confirmed", "declined"))
            if row["status"] == "confirmed" and row["start_at"] <= now:
                allowed.add("no_show")
                if row["end_at"] <= now:
                    allowed.add("completed")
        if status not in allowed:
            raise Forbidden
        await db.run(
            "UPDATE bookings SET status=?,revision=revision+1,updated_at=? WHERE id=?",
            status,
            now,
            booking_id,
        )
        row = await get_booking(db, uid, booking_id, admin)
        await schedule(db, cfg, row, status, now)
        return row
