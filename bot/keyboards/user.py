from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup

from bot import texts as t

Rows = list[list[tuple[str, str]]]


def keyboard(rows: Rows) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text=label,
                    **(
                        {"url": action}
                        if action.startswith("https://")
                        else {"callback_data": action}
                    ),
                )
                for label, action in row
            ]
            for row in rows
            if row
        ]
    )


def nav(back: str = "home", cancel: bool = False) -> Rows:
    return [[(t.BACK, back)] + ([(t.CANCEL, "home")] if cancel else [])]
