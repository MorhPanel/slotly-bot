from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Any

import aiosqlite

from bot import texts as t
from bot.config import Settings

Record = dict[str, Any]


class Database:
    def __init__(self, conn: aiosqlite.Connection) -> None:
        self.conn = conn

    async def all(self, sql: str, *args: object) -> list[Record]:
        return [dict(row) for row in await self.conn.execute_fetchall(sql, args)]

    async def one(self, sql: str, *args: object) -> Record:
        return next(iter(await self.all(sql, *args)), {})

    async def run(self, sql: str, *args: object) -> int:
        async with self.conn.execute(sql, args) as cur:
            return cur.lastrowid or 0

    async def register(self, uid: int, username: str | None, first: str) -> None:
        await self.run(
            """INSERT INTO users(id,username,first_name) VALUES(?,?,?)
        ON CONFLICT(id) DO UPDATE SET username=excluded.username,first_name=excluded.first_name,
        updated_at=unixepoch(),is_reachable=1""",
            uid,
            username,
            first,
        )


@asynccontextmanager
async def connect(cfg: Settings, write: bool = False) -> AsyncIterator[Database]:
    async with aiosqlite.connect(cfg.path, isolation_level=None, timeout=10) as conn:
        conn.row_factory = aiosqlite.Row
        await conn.execute("PRAGMA foreign_keys=ON")
        if write:
            await conn.execute("BEGIN IMMEDIATE")
        try:
            yield Database(conn)
            if write:
                await conn.commit()
        except BaseException:
            if write:
                await conn.rollback()
            raise


async def add_barber(db: Database, name: str) -> int:
    bid = await db.run("INSERT INTO barbers(name) VALUES(?)", name)
    for day in range(7):
        await db.run("INSERT INTO working_hours VALUES(?,?,'09:00','19:00',?)", bid, day, day != 6)
        await db.run("INSERT INTO breaks VALUES(?,?,'13:00','14:00')", bid, day)
    return bid


async def initialize(cfg: Settings) -> None:
    cfg.path.parent.mkdir(parents=True, exist_ok=True)
    async with connect(cfg) as db:
        await db.run("PRAGMA journal_mode=WAL")
        await db.conn.executescript(
            Path(__file__).with_name("schema.sql").read_text(encoding="utf8")
        )
    async with connect(cfg, True) as db:
        if not await db.one("SELECT id FROM services LIMIT 1"):
            for s in t.SERVICES:
                await db.run(
                    "INSERT INTO services(name,duration_minutes,price_cents) VALUES(?,?,?)", *s
                )
            for name, skills in zip(t.STAFF, [(1, 2, 3, 4), (1, 2, 5), range(1, 7)], strict=True):
                bid = await add_barber(db, name)
                for sid in skills:
                    await db.run("INSERT INTO barber_services VALUES(?,?)", bid, sid)
        await db.run("UPDATE barbers SET telegram_id=NULL")
        for i, uid in enumerate(cfg.staff, 1):
            await db.run("UPDATE barbers SET telegram_id=? WHERE id=?", uid, i)
        await db.run("UPDATE broadcasts SET status='interrupted' WHERE status='sending'")
