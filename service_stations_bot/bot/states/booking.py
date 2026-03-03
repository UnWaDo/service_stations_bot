from aiogram.fsm.state import State, StatesGroup


class BookingStates(StatesGroup):
    select_station = State()
    enter_car_brand = State()
    enter_car_model = State()
    enter_vin = State()
    enter_description = State()
    confirm_booking = State()
