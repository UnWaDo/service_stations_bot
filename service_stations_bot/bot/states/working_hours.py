from aiogram.fsm.state import State, StatesGroup


class WorkingHoursStates(StatesGroup):
    select_station = State()
    show_hours = State()
