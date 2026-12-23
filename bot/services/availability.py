from collections import defaultdict
from datetime import date, datetime, time, timedelta
from zoneinfo import ZoneInfo

from bot.config import Settings
from bot.database.connection import Database, Record

Slots = dict[int, list[int]]
Calendar = dict[str, Slots]


def local(day: date, clock: str, zone: ZoneInfo) -> int:
    return int(datetime.combine(day, time.fromisoformat(clock), zone).timestamp())


def day_slots(
    cfg: Settings, day: date, hours: Record, duration: int, busy: list[tuple[int, int]], now: int
) -> list[int]:
    if not hours or not hours["is_working"]:
        return []
    opening = local(day, hours["start_time"], cfg.zone)
    closing = local(day, hours["end_time"], cfg.zone)
    span = (duration + cfg.buffer) * 60
    result = []
    for start in range(opening, closing - span + 1, cfg.step * 60):
        if start < now + cfg.lead * 60 or datetime.fromtimestamp(start, cfg.zone).fold:
            continue
        if not any(start < end and start + span > begin for begin, end in busy):
            result.append(start)
    return result


async def availability(
    db: Database,
    cfg: Settings,
    sid: int,
    bid: int,
    now: int,
    exclude: int = 0,
    only: str = "",
    duration: int = 0,
) -> Calendar:
    service = await db.one("SELECT * FROM services WHERE id=? AND is_active=1", sid)
    if not service:
        return {}
    staff = await db.all(
        """SELECT b.id FROM barbers b JOIN barber_services s ON b.id=s.barber_id
        WHERE s.service_id=? AND b.is_active=1 AND (?=0 OR b.id=?) ORDER BY b.id""",
        sid,
        bid,
        bid,
    )
    hours = {(r["barber_id"], r["weekday"]): r for r in await db.all("SELECT * FROM working_hours")}
    breaks = defaultdict(list)
    for r in await db.all("SELECT * FROM breaks"):
        breaks[r["barber_id"], r["weekday"]].append(r)
    occupied = defaultdict(list)
    horizon = now + (cfg.days + 2) * 86400
    for r in await db.all(
        """SELECT barber_id,start_at,end_at+buffer_minutes*60 AS finish FROM bookings
        WHERE id!=? AND status IN ('pending','confirmed','completed') AND start_at<? AND end_at+buffer_minutes*60>?
        UNION ALL SELECT barber_id,start_at,end_at FROM blocked_slots WHERE start_at<? AND end_at>?""",
        exclude,
        horizon,
        now,
        horizon,
        now,
    ):
        occupied[r["barber_id"]].append((r["start_at"], r["finish"]))
    result = {}
    today = datetime.fromtimestamp(now, cfg.zone).date()
    for offset in range(cfg.days + 1):
        day = today + timedelta(days=offset)
        if only and only != day.isoformat():
            continue
        slots = defaultdict(list)
        for member in staff:
            barber = member["id"]
            key = (barber, day.weekday())
            busy = occupied[barber] + [
                (local(day, b["start_time"], cfg.zone), local(day, b["end_time"], cfg.zone))
                for b in breaks[key]
            ]
            for start in day_slots(
                cfg, day, hours.get(key, {}), duration or service["duration_minutes"], busy, now
            ):
                slots[start].append(barber)
        result[day.isoformat()] = dict(sorted(slots.items()))
    return result
