from aiogram.filters.callback_data import CallbackData


class StationCallback(CallbackData, prefix="st"):
    id: int


class PaginationCallback(CallbackData, prefix="pg"):
    page: int


class AdminActionCallback(CallbackData, prefix="adm"):
    action: str  # processed, view, comment, lock, edit_hours
    type: str  # call, order, booking, station
    id: int
