from aiogram.fsm.state import State, StatesGroup


class OrderCheckStates(StatesGroup):
    select_station = State()
    enter_order_number = State()
