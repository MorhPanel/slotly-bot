import logging
from logging.handlers import RotatingFileHandler
from pathlib import Path
from traceback import extract_tb

from bot.config import Settings


def describe(exc: BaseException) -> str:
    frames = extract_tb(exc.__traceback__)
    origin = f"{Path(frames[-1].filename).name}:{frames[-1].lineno}" if frames else "runtime"
    return f"{type(exc).__name__} at {origin}"


class SafeFormatter(logging.Formatter):
    def __init__(self, cfg: Settings) -> None:
        super().__init__("%(asctime)s %(levelname)s %(name)s: %(message)s")
        self.token = cfg.token

    def format(self, record: logging.LogRecord) -> str:
        if record.exc_info and record.exc_info[1]:
            return f"{record.levelname} {record.name}: {describe(record.exc_info[1])}"
        return super().format(record).replace(self.token, "[redacted]")


def configure(cfg: Settings) -> None:
    cfg.log.parent.mkdir(parents=True, exist_ok=True)
    handlers = [
        logging.StreamHandler(),
        RotatingFileHandler(cfg.log, maxBytes=2000000, backupCount=3, encoding="utf8"),
    ]
    for handler in handlers:
        handler.setFormatter(SafeFormatter(cfg))
    logging.basicConfig(level=logging.INFO, handlers=handlers)
    logging.getLogger("apscheduler").setLevel(logging.WARNING)
