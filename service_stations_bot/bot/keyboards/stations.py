from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.utils.keyboard import InlineKeyboardBuilder
from service_stations_bot.config import settings
from service_stations_bot.database.connection import database
from service_stations_bot.database.repository import ServiceStationRepository
from service_stations_bot.bot.keyboards.callback_data import (
    StationCallback,
    PaginationCallback,
)


async def get_stations_keyboard(page: int = 1) -> InlineKeyboardMarkup:
    async with database.async_session() as session:
        stations = await ServiceStationRepository.get_paginated(
            session, page=page, per_page=settings.application.max_stations_per_page
        )
        total_stations = await ServiceStationRepository.count(session)

    builder = InlineKeyboardBuilder()

    for station in stations:
        builder.button(
            text=f"📍 {station.name}", callback_data=StationCallback(id=station.id)
        )

    builder.adjust(2)

    if total_stations > settings.application.max_stations_per_page:
        row_buttons = []

        if page > 1:
            row_buttons.append(
                InlineKeyboardButton(
                    text="⬅️ Назад",
                    callback_data=PaginationCallback(page=page - 1).pack(),
                )
            )

        row_buttons.append(
            InlineKeyboardButton(
                text=f"Страница {page}", callback_data="stations:current"
            )
        )

        if page * settings.application.max_stations_per_page < total_stations:
            row_buttons.append(
                InlineKeyboardButton(
                    text="Вперед ➡️",
                    callback_data=PaginationCallback(page=page + 1).pack(),
                )
            )

        builder.row(*row_buttons)

    builder.row(InlineKeyboardButton(text="❌ Отмена", callback_data="cancel"))

    return builder.as_markup()


def get_back_to_stations_keyboard(page: int = 1) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.button(text="⬅️ Назад к списку", callback_data=PaginationCallback(page=page))
    builder.button(text="🏠 В меню", callback_data="main_menu")
    builder.adjust(1)
    return builder.as_markup()
