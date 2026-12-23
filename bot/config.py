from dataclasses import dataclass, field
from os import getenv
from pathlib import Path
from zoneinfo import ZoneInfo

from dotenv import load_dotenv


@dataclass(frozen=True)
class Settings:
    token: str = field(repr=False)
    admins: tuple[int, ...]
    staff: tuple[int | None, ...]
    zone: ZoneInfo
    path: Path
    auto: bool
    days: int
    step: int
    buffer: int
    lead: int
    cutoff: int
    flood: float
    delay: float
    log: Path


def load() -> Settings:
    load_dotenv(".env")
    token = getenv("BOT_TOKEN", "").strip()
    admins = tuple(dict.fromkeys(int(x) for x in getenv("ADMIN_IDS", "").split(",") if x.strip()))
    staff = tuple(int(x) if x.strip() else None for x in getenv("BARBER_IDS", ",,").split(","))
    linked = [x for x in staff if x is not None]
    if len(set(linked)) != len(linked) or any(x <= 0 for x in linked):
        raise ValueError("BARBER_IDS must contain distinct positive Telegram IDs")
    if not token or not admins or any(x <= 0 for x in admins):
        raise ValueError("Set BOT_TOKEN and positive ADMIN_IDS in .env")
    auto = getenv("AUTO_CONFIRM", "true").lower()
    if auto not in ("true", "false"):
        raise ValueError("AUTO_CONFIRM must be true or false")

    def number(key: str, default: int, minimum: int = 0, maximum: int = 1440) -> int:
        value = int(getenv(key, str(default)))
        if not minimum <= value <= maximum:
            raise ValueError(f"Invalid {key}")
        return value

    return Settings(
        token,
        admins,
        staff,
        ZoneInfo(getenv("TIMEZONE", "America/New_York")),
        Path(getenv("DATABASE_PATH", "data/slotly.db")),
        auto == "true",
        number("BOOKING_WINDOW_DAYS", 30, 1, 365),
        number("SLOT_INTERVAL_MINUTES", 15, 5, 120),
        number("BUFFER_MINUTES", 10),
        number("MIN_LEAD_MINUTES", 120, 0, 525600),
        number("CANCEL_LIMIT_MINUTES", 180, 0, 525600),
        max(0.1, float(getenv("ANTIFLOOD_SECONDS", "0.7"))),
        max(0.05, float(getenv("BROADCAST_DELAY", "0.1"))),
        Path(getenv("LOG_FILE", "logs/slotly.log")),
    )
