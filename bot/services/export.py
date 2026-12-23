import csv
from datetime import datetime
from io import StringIO

from bot.config import Settings
from bot.database.connection import Database


def safe(value: object) -> str:
    text = "" if value is None else str(value)
    return (
        "'" + text
        if text.lstrip().startswith(("=", "+", "-", "@")) or text.startswith(("\t", "\r", "\n"))
        else text
    )


async def export_csv(db: Database, cfg: Settings, start: int, end: int) -> bytes:
    output = StringIO(newline="")
    writer = csv.writer(output)
    writer.writerow(
        ["ID", "Start", "End", "Barber", "Service", "Name", "Phone", "Notes", "USD", "Status"]
    )
    rows = await db.all(
        "SELECT * FROM bookings WHERE start_at>=? AND start_at<? ORDER BY start_at", start, end
    )
    for row in rows:
        writer.writerow(
            [
                row["id"],
                *(
                    datetime.fromtimestamp(row[k], cfg.zone).isoformat()
                    for k in ("start_at", "end_at")
                ),
                *(
                    safe(row[k])
                    for k in (
                        "barber_name",
                        "service_name",
                        "client_name",
                        "client_phone",
                        "comment",
                    )
                ),
                f"{row['price_cents'] / 100:.2f}",
                row["status"],
            ]
        )
    return output.getvalue().encode("utf-8-sig")
