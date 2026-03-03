from aiogram.fsm.state import State, StatesGroup


class CallRequestStates(StatesGroup):
    select_station = State()
    enter_phone = State()
    enter_name = State()
    confirm_request = State()
