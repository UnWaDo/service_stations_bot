from aiogram.fsm.state import StatesGroup, State


class AdminStationStates(StatesGroup):
    edit_working_hours = State()
