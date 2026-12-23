import re
from datetime import UTC, datetime

from bot import texts as t
from bot.database.connection import Record


def calendar_file(row: Record) -> bytes:
    def stamp(value: int) -> str:
        return datetime.fromtimestamp(value, UTC).strftime("%Y%m%dT%H%M%SZ")

    def clean(text: str) -> str:
        return re.sub(r"([\\;,])", r"\\\1", " ".join(text.splitlines()))

    lines = [
        "BEGIN:VCALENDAR",
        "VERSION:2.0",
        "PRODID:-//Slotly//Appointments//EN",
        "BEGIN:VEVENT",
        f"UID:slotly-{row['id']}-{row['created_at']}@slotly.local",
        f"SEQUENCE:{row['revision']}",
        "DTSTAMP:" + stamp(row["updated_at"]),
        "DTSTART:" + stamp(row["start_at"]),
        "DTEND:" + stamp(row["end_at"]),
        "SUMMARY:" + clean(row["service_name"] + " - " + row["barber_name"]),
        "LOCATION:" + clean(t.ADDRESS),
        "END:VEVENT",
        "END:VCALENDAR",
    ]
    output = bytearray()
    for line in lines:
        size = 0
        for char in line:
            raw = char.encode()
            if size + len(raw) > 75:
                output.extend(b"\r\n ")
                size = 1
            output.extend(raw)
            size += len(raw)
        output.extend(b"\r\n")
    return bytes(output)
