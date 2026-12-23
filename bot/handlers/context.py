from dataclasses import dataclass
from datetime import datetime
from html import escape
from secrets import token_hex

from aiogram.exceptions import TelegramBadRequest
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State
from aiogram.types import KeyboardButton, Message, ReplyKeyboardMarkup, ReplyKeyboardRemove

from bot import texts as t
from bot.config import Settings
from bot.database.connection import Database, Record
from bot.keyboards.user import Rows, keyboard, nav
from bot.states.flow import Flow


@dataclass
class Screen:
    cfg: Settings
    db: Database
    user: Record
    message: Message
    state: FSMContext
    data: Record
    edit: bool
    step: str | None

    @property
    def uid(self) -> int:
        return self.user["id"]

    @property
    def admin(self) -> bool:
        return self.uid in self.cfg.admins

    @property
    def text(self) -> str:
        return (self.message.text or "").strip() if not self.edit else ""

    def when(self, start: int) -> str:
        return datetime.fromtimestamp(start, self.cfg.zone).strftime(t.FORMAT)

    async def show(self, text: str, rows: Rows | None = None, step: State = Flow.choosing) -> None:
        nonce = token_hex(4)
        self.data["_key"] = nonce
        self.data["_actions"] = [
            action
            for row in (rows or nav())
            for _, action in row
            if not action.startswith("https://")
        ]
        await self.state.set_data(self.data)
        await self.state.set_state(step)
        markup = keyboard(
            [
                [
                    (label, action if action.startswith("https://") else f"{nonce}|{action}")
                    for label, action in row
                ]
                for row in (rows or nav())
            ]
        )
        if self.edit and self.message.text:
            try:
                await self.message.edit_text(text, reply_markup=markup)
                return
            except TelegramBadRequest:
                pass
        await self.message.answer(text, reply_markup=markup)

    async def share(self) -> None:
        await self.message.answer(
            t.SHARE_HINT,
            reply_markup=ReplyKeyboardMarkup(
                keyboard=[[KeyboardButton(text=t.SHARE, request_contact=True)]],
                resize_keyboard=True,
                one_time_keyboard=True,
            ),
        )

    async def remove_keyboard(self) -> None:
        await self.message.answer(t.RECEIVED, reply_markup=ReplyKeyboardRemove())


def detail(cfg: Settings, row: Record, staff: bool = False) -> str:
    who = (
        f"{row['client_name']} · {row['client_phone']} {row['comment'] or ''}"
        if staff
        else t.ADDRESS
    )
    text = t.DETAIL.format(
        row["id"],
        t.STATUS[row["status"]],
        escape(row["service_name"]),
        escape(row["barber_name"]),
        row["price_cents"] / 100,
        datetime.fromtimestamp(row["start_at"], cfg.zone).strftime(t.FORMAT),
        datetime.fromtimestamp(row["end_at"], cfg.zone).strftime("%H:%M"),
        escape(who),
    )
    if staff and row["attendance_confirmed"]:
        text += "\n" + t.ATTENDED
    return text


def pages(prefix: str, page: int, more: bool) -> Rows:
    row = []
    if page:
        row.append((t.PREVIOUS, f"{prefix}:{page - 1}"))
    if more:
        row.append((t.NEXT, f"{prefix}:{page + 1}"))
    return [row] if row else []
