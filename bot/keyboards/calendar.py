from calendar import Calendar
from datetime import date, datetime

from bot import texts as t
from bot.config import Settings
from bot.keyboards.user import Rows
from bot.services.availability import Calendar as Grid


def calendar(grid: Grid, month: str) -> Rows:
    months = sorted({day[:7] for day in grid})
    if month not in months:
        month = months[0]
    pos = months.index(month)
    first = date.fromisoformat(month + "-01")
    header = []
    if pos:
        header.append(("‹", "dates:" + months[pos - 1]))
    header.append((first.strftime(t.MONTH), "noop"))
    if pos + 1 < len(months):
        header.append(("›", "dates:" + months[pos + 1]))
    rows = [header, [(d, "noop") for d in t.WEEK]]
    for week in Calendar().monthdayscalendar(first.year, first.month):
        row = []
        for number in week:
            key = f"{month}-{number:02}"
            row.append(
                (str(number) if grid.get(key) else "–", "day:" + key if key in grid else "noop")
            )
        rows.append(row)
    return rows


def times(cfg: Settings, slots: list[int]) -> Rows:
    keys = [(datetime.fromtimestamp(s, cfg.zone).strftime("%H:%M"), f"time:{s}") for s in slots]
    return [keys[i : i + 4] for i in range(0, len(keys), 4)]
