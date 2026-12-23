from aiogram import Bot
from apscheduler.schedulers.asyncio import AsyncIOScheduler

from bot.config import Settings
from bot.services.notifications import morning, send_due, waitlist


def start(bot: Bot, cfg: Settings) -> AsyncIOScheduler:
    scheduler = AsyncIOScheduler(
        timezone=cfg.zone, job_defaults={"coalesce": True, "max_instances": 1}
    )
    scheduler.add_job(send_due, "interval", seconds=3, args=(bot, cfg))
    scheduler.add_job(waitlist, "interval", seconds=60, args=(bot, cfg))
    scheduler.add_job(morning, "cron", hour=8, minute=0, args=(bot, cfg))
    scheduler.start()
    return scheduler
