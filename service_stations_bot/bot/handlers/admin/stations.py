import logging
from aiogram import Router, F
from aiogram.fsm.context import FSMContext
from aiogram.types import (
    Message,
    CallbackQuery,
    InlineKeyboardMarkup,
    InlineKeyboardButton,
)
from aiogram.filters import Command, StateFilter

from service_stations_bot.database.repository import ServiceStationRepository
from service_stations_bot.bot.keyboards.callback_data import AdminActionCallback
from service_stations_bot.bot.states.admin import AdminStationStates

logger = logging.getLogger(__name__)
router = Router()


@router.callback_query(AdminActionCallback.filter(F.action == "edit_hours"))
async def handle_edit_hours(
    callback: CallbackQuery,
    callback_data: AdminActionCallback,
    state: FSMContext,
    session,
):
    station = await ServiceStationRepository.get_by_id(session, callback_data.id)
    if not station:
        await callback.answer("❌ Станция не найдена.")
        return

    await state.update_data(edit_station_id=station.id)
    await state.set_state(AdminStationStates.edit_working_hours)

    await callback.message.answer(
        f"📝 <b>Изменение часов работы: {station.name}</b>\n\n"
        f"Текущие часы работы:\n<code>{station.working_hours or 'не указаны'}</code>\n\n"
        f"Введите новые часы работы или нажмите 'Отмена':",
        parse_mode="HTML",
    )
    await callback.answer()


@router.message(StateFilter(AdminStationStates.edit_working_hours))
async def process_new_working_hours(message: Message, state: FSMContext, session):
    data = await state.get_data()
    station_id = data.get("edit_station_id")

    new_hours = message.text.strip()

    station = await ServiceStationRepository.update_working_hours(
        session, station_id, new_hours
    )

    if station:
        await message.answer(
            f"✅ <b>Часы работы обновлены для {station.name}</b>\n\n"
            f"Новое расписание:\n<code>{station.working_hours}</code>",
            parse_mode="HTML",
        )
    else:
        await message.answer("❌ Ошибка при обновлении часов работы.")

    await state.clear()


@router.message(Command("admin_stations"))
async def cmd_admin_stations(message: Message, session):
    stations = await ServiceStationRepository.get_all(session, active_only=False)

    if not stations:
        await message.answer("❌ Нет станций в базе данных.")
        return

    await message.answer("🏢 <b>Список станций техобслуживания</b>", parse_mode="HTML")

    for station in stations:
        status = "✅ Активна" if station.is_active else "❌ Неактивна"
        text = (
            f"<b>{station.name}</b>\n"
            f"📍 Адрес: {station.address or 'не указан'}\n"
            f"🕐 Часы работы: {station.working_hours or 'не указаны'}\n"
            f"Статус: {status}"
        )

        keyboard = InlineKeyboardMarkup(
            inline_keyboard=[
                [
                    InlineKeyboardButton(
                        text="📝 Изменить часы работы",
                        callback_data=AdminActionCallback(
                            action="edit_hours", type="station", id=station.id
                        ).pack(),
                    )
                ]
            ]
        )

        await message.answer(text, parse_mode="HTML", reply_markup=keyboard)
