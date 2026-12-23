import asyncio

from aiogram import Bot

from bot import texts as t
from bot.config import Settings
from bot.database.connection import connect
from bot.services.notifications import deliver


async def broadcast(bot: Bot, cfg: Settings, job_id: int) -> None:
    async with connect(cfg) as db:
        job = await db.one("SELECT * FROM broadcasts WHERE id=?", job_id)
        counts = dict(delivered=0, skipped=0, failed=0)
        for user in await db.all("SELECT id,is_reachable,is_blocked FROM users"):
            if not user["is_reachable"] or user["is_blocked"]:
                counts["skipped"] += 1
                continue
            status = await deliver(bot, user["id"], job["text"], photo=job["photo_id"])
            counts[status] += 1
            if status == "skipped":
                await db.run("UPDATE users SET is_reachable=0 WHERE id=?", user["id"])
            await asyncio.sleep(cfg.delay)
        await db.run(
            "UPDATE broadcasts SET status='done',delivered=?,skipped=?,failed=? WHERE id=?",
            *counts.values(),
            job_id,
        )
        await deliver(bot, job["admin_id"], t.REPORT.format(*counts.values()))
