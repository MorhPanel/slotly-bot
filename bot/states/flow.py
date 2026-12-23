from aiogram.fsm.state import State, StatesGroup


class Flow(StatesGroup):
    choosing = State()
    name = State()
    phone = State()
    note = State()
    review = State()
    admin = State()
    broadcast = State()
    confirm = State()
