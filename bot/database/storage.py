import json
from typing import Any, Mapping

from aiogram.fsm.state import State
from aiogram.fsm.storage.base import BaseStorage, DefaultKeyBuilder, StateType, StorageKey

from bot.config import Settings
from bot.database.connection import Record, connect


class SQLiteStorage(BaseStorage):
    def __init__(self, cfg: Settings) -> None:
        self.cfg = cfg
        self.keys = DefaultKeyBuilder(with_bot_id=True)

    async def read(self, key: StorageKey) -> Record:
        async with connect(self.cfg) as db:
            return await db.one(
                "SELECT * FROM fsm_storage WHERE storage_key=?", self.keys.build(key)
            )

    async def get_state(self, key: StorageKey) -> str | None:
        return (await self.read(key)).get("state")

    async def get_data(self, key: StorageKey) -> dict[str, Any]:
        return json.loads((await self.read(key)).get("data", "{}"))

    async def set_state(self, key: StorageKey, state: StateType = None) -> None:
        async with connect(self.cfg) as db:
            await db.run(
                """INSERT INTO fsm_storage(storage_key,state) VALUES(?,?)
            ON CONFLICT(storage_key) DO UPDATE SET state=excluded.state,updated_at=unixepoch()""",
                self.keys.build(key),
                state.state if isinstance(state, State) else state,
            )

    async def set_data(self, key: StorageKey, data: Mapping[str, Any]) -> None:
        async with connect(self.cfg) as db:
            await db.run(
                """INSERT INTO fsm_storage(storage_key,data) VALUES(?,?)
            ON CONFLICT(storage_key) DO UPDATE SET data=excluded.data,updated_at=unixepoch()""",
                self.keys.build(key),
                json.dumps(dict(data)),
            )

    async def close(self) -> None:
        pass
