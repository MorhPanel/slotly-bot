from datetime import date, datetime

from bot.config import Settings
from bot.database.connection import connect
from bot.services.availability import availability, local


async def test_calendar(cfg: Settings) -> None:
    day = date(2027, 1, 15)

    def at(clock: str) -> int:
        return local(day, clock, cfg.zone)

    async with connect(cfg) as db:
        await db.run(
            "INSERT INTO blocked_slots(barber_id,start_at,end_at) VALUES(1,?,?)",
            at("10:00"),
            at("10:40"),
        )
        days = await availability(db, cfg, 1, 1, at("07:15"))
        slots = days[day.isoformat()]
        for clock in ("09:00", "09:30", "10:00", "10:30", "12:30", "13:15", "18:30"):
            assert at(clock) not in slots
        for clock in ("09:15", "10:45", "14:00", "18:15"):
            assert at(clock) in slots
        assert not days["2027-01-17"]
        assert "2027-01-14" not in days
        assert len(days) == 31
        any_slots = await availability(db, cfg, 1, 0, at("07:00"))
        assert any_slots[str(day)][at("10:00")] == [2, 3]
        assert not (await availability(db, cfg, 3, 2, at("07:00")))[str(day)]


async def test_dst(cfg: Settings) -> None:
    async with connect(cfg) as db:
        grid = await availability(db, cfg, 1, 1, local(date(2027, 3, 13), "00:00", cfg.zone))
        for key in ("2027-03-13", "2027-03-15"):
            assert datetime.fromtimestamp(min(grid[key]), cfg.zone).hour == 9
        assert min(grid["2027-03-15"]) - min(grid["2027-03-13"]) == 47 * 3600
