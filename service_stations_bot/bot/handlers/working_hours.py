import logging
from aiogram import Router, F
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message
from aiogram.filters import StateFilter

from service_stations_bot.bot.keyboards.stations import (
    get_stations_keyboard,
    get_back_to_stations_keyboard,
)
from service_stations_bot.bot.keyboards.callback_data import (
    StationCallback,
    PaginationCallback,
)
from service_stations_bot.bot.states.working_hours import WorkingHoursStates
from service_stations_bot.database.repository import ServiceStationRepository
from service_stations_bot.utils.telegram import safe_edit
from service_stations_bot.bot.texts import Messages

logger = logging.getLogger(__name__)
router = Router()


@router.callback_query(PaginationCallback.filter(), StateFilter(WorkingHoursStates))
@router.callback_query(PaginationCallback.filter(), StateFilter(None))
async def handle_stations_page(
    callback: CallbackQuery, callback_data: PaginationCallback
):
    await safe_edit(
        callback.message,
        Messages.SELECT_STATION,
        reply_markup=await get_stations_keyboard(callback_data.page),
    )
    await callback.answer()


@router.callback_query(StationCallback.filter(), StateFilter(WorkingHoursStates))
@router.callback_query(StationCallback.filter(), StateFilter(None))
async def handle_station_selection(
    callback: CallbackQuery, callback_data: StationCallback, state: FSMContext, session
):
    station = await ServiceStationRepository.get_by_id(session, callback_data.id)

    if not station:
        await safe_edit(
            callback.message,
            Messages.STATION_NOT_FOUND,
            reply_markup=await get_stations_keyboard(),
        )
        await callback.answer()
        return

    await state.update_data(selected_station_id=callback_data.id)
    await state.set_state(WorkingHoursStates.show_hours)

    response_text = Messages.STATION_INFO.format(
        name=station.name,
        address=station.address,
        phone=station.phone or "не указан",
        email=station.email or "не указан",
        working_hours=station.working_hours or "не указаны",
    )

    await safe_edit(
        callback.message,
        response_text,
        parse_mode="HTML",
        reply_markup=get_back_to_stations_keyboard(),
    )
    await callback.answer()


@router.callback_query(F.data == "stations:current")
async def handle_current_page(callback: CallbackQuery):
    await callback.answer("Текущая страница")


@router.message(F.text == "🕐 Узнать часы работы")
async def start_working_hours(message: Message, state: FSMContext):
    await state.set_state(WorkingHoursStates.select_station)
    await message.answer(
        Messages.SELECT_STATION, reply_markup=await get_stations_keyboard()
    )
