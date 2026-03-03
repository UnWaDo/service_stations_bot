import logging
import re
from datetime import datetime
from aiogram import Bot, Router, F
from aiogram.fsm.context import FSMContext
from aiogram.types import Message, CallbackQuery
from aiogram.filters import StateFilter

from service_stations_bot.bot.handlers.admin import (
    create_admin_notification_keyboard,
)
from service_stations_bot.config import settings
from service_stations_bot.bot.keyboards.main_menu import (
    get_main_menu_keyboard,
    get_cancel_keyboard,
    get_confirmation_keyboard,
    get_phone_request_keyboard,
    get_skip_keyboard,
)
from service_stations_bot.bot.keyboards.stations import get_stations_keyboard
from service_stations_bot.bot.keyboards.callback_data import (
    StationCallback,
    PaginationCallback,
)
from service_stations_bot.bot.states.call_request import CallRequestStates
from service_stations_bot.database.repository import (
    CallRequestRepository,
    ServiceStationRepository,
)
from service_stations_bot.utils.user import get_user_mention
from service_stations_bot.utils.telegram import safe_edit, send_admin_notifications
from service_stations_bot.bot.texts import Messages

logger = logging.getLogger(__name__)
router = Router()


@router.callback_query(PaginationCallback.filter(), StateFilter(CallRequestStates))
@router.callback_query(PaginationCallback.filter(), StateFilter(None))
async def handle_call_stations_page(
    callback: CallbackQuery, callback_data: PaginationCallback
):
    await safe_edit(
        callback.message,
        Messages.SELECT_STATION,
        reply_markup=await get_stations_keyboard(callback_data.page),
    )
    await callback.answer()


@router.message(F.text == "📞 Заказать звонок")
async def start_call_request(message: Message, state: FSMContext):
    await state.set_state(CallRequestStates.select_station)
    await message.answer(
        Messages.CALL_START,
        parse_mode="HTML",
        reply_markup=await get_stations_keyboard(),
    )


def clean_phone_number(phone: str) -> str:
    return re.sub(r"[\s\-\(\)]+", "", phone)


def validate_russian_phone(phone: str) -> bool:
    cleaned = clean_phone_number(phone)
    return bool(re.match(settings.application.phone_validation_regex, cleaned))


def format_phone_for_display(phone: str) -> str:
    cleaned = clean_phone_number(phone)
    if len(cleaned) == 12 and cleaned.startswith("+7"):
        return f"+7 ({cleaned[2:5]}) {cleaned[5:8]}-{cleaned[8:10]}-{cleaned[10:]}"
    return phone


@router.callback_query(StationCallback.filter(), StateFilter(CallRequestStates))
@router.callback_query(StationCallback.filter(), StateFilter(None))
async def handle_station_selection_for_call(
    callback: CallbackQuery, callback_data: StationCallback, state: FSMContext, session
):
    station = await ServiceStationRepository.get_by_id(session, callback_data.id)

    if station:
        await state.update_data(station_id=callback_data.id, station_name=station.name)
        await state.set_state(CallRequestStates.enter_phone)
        await callback.message.delete()
        await callback.message.answer(
            Messages.CALL_PHONE_PROMPT.format(station_name=station.name),
            parse_mode="HTML",
            reply_markup=get_phone_request_keyboard(),
        )
    else:
        await safe_edit(
            callback.message,
            Messages.STATION_NOT_FOUND,
            reply_markup=await get_stations_keyboard(),
        )

    await callback.answer()


@router.message(StateFilter(CallRequestStates.enter_phone), F.contact | F.text)
async def process_phone_number(message: Message, state: FSMContext):
    if message.contact:
        phone = clean_phone_number(message.contact.phone_number)
    else:
        phone = clean_phone_number(message.text)

    if not validate_russian_phone(phone):
        await message.answer(
            Messages.ERR_PHONE_FORMAT,
            parse_mode="HTML",
            reply_markup=get_phone_request_keyboard(),
        )
        return

    await state.update_data(phone_number=phone)
    await state.set_state(CallRequestStates.enter_name)

    await message.answer(
        Messages.CALL_NAME_PROMPT,
        reply_markup=get_cancel_keyboard(),
    )


@router.message(StateFilter(CallRequestStates.enter_name))
async def process_name(message: Message, state: FSMContext, session):
    name = message.text.strip()

    if not name:
        await message.answer(
            Messages.ERR_EMPTY,
            reply_markup=get_cancel_keyboard(),
        )
        return

    if len(name) > 100:
        await message.answer(
            Messages.ERR_TOO_LONG.format(max_len=100),
            reply_markup=get_cancel_keyboard(),
        )
        return

    await state.update_data(name=name)
    await state.set_state(CallRequestStates.confirm_request)

    data = await state.get_data()
    phone_formatted = format_phone_for_display(data["phone_number"])
    station_id = data.get("station_id")

    station_info = ""
    if station_id:
        station = await ServiceStationRepository.get_by_id(session, station_id)
        if station:
            station_info = f"📍 Станция: {station.name}\n"

    response_text = Messages.CALL_CONFIRM.format(
        phone=phone_formatted,
        name=name,
        station_info=station_info,
    )

    await message.answer(
        response_text, parse_mode="HTML", reply_markup=get_confirmation_keyboard()
    )


@router.callback_query(
    StateFilter(CallRequestStates.confirm_request), F.data == "confirm_yes"
)
async def confirm_call_request(
    callback: CallbackQuery, state: FSMContext, session, db_user
):
    data = await state.get_data()
    phone_number = data["phone_number"]
    name = data.get("name")
    station_id = data.get("station_id")

    call_request = await CallRequestRepository.create(
        session,
        user_id=db_user.id,
        phone_number=phone_number,
        name=name,
        station_id=station_id,
    )

    call_request_id = call_request.id

    await state.set_state(None)

    response_text = Messages.CALL_SUCCESS.format(
        phone=format_phone_for_display(phone_number),
        name=name,
    )

    await safe_edit(callback.message, response_text, parse_mode="HTML")
    await callback.message.answer(
        Messages.MENU_MAIN, reply_markup=get_main_menu_keyboard()
    )

    await notify_admin_about_call_request(
        callback.bot,
        call_request_id,
        phone_number,
        name,
        station_id,
        callback.from_user,
        session,
    )
    await callback.answer()


@router.callback_query(
    StateFilter(CallRequestStates.confirm_request), F.data == "confirm_no"
)
async def decline_call_request(callback: CallbackQuery, state: FSMContext):
    await state.set_state(CallRequestStates.enter_phone)
    await callback.message.delete()

    data = await state.get_data()
    station_name = data.get("station_name", "выбранная")

    await callback.message.answer(
        Messages.CALL_PHONE_PROMPT.format(station_name=station_name),
        parse_mode="HTML",
        reply_markup=get_phone_request_keyboard(),
    )
    await callback.answer()


async def notify_admin_about_call_request(
    bot: Bot,
    request_id: int,
    phone_number: str,
    name: str,
    station_id: int,
    user,
    session,
):
    try:
        station = await ServiceStationRepository.get_by_id(session, station_id)

        notification_text = (
            f"📞 <b>Новая заявка на звонок</b>\n\n"
            f"📱 <b>Телефон:</b> {format_phone_for_display(phone_number)}\n"
            f"👤 <b>Имя:</b> {name}\n"
        )

        if station:
            notification_text += f"📍 <b>Станция:</b> {station.name}\n"

        notification_text += (
            f"👤 <b>Пользователь:</b> {get_user_mention(user)} (ID: {user.id})\n"
            f"🕐 <b>Время:</b> {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n\n"
            f"<i>Пользователь ожидает обратного звонка.</i>"
        )

        keyboard = await create_admin_notification_keyboard(
            "call", request_id, status="PD"
        )

        await send_admin_notifications(
            bot,
            notification_text,
            reply_markup=keyboard,
            station_chat_id=station.notification_chat_id if station else None,
        )
    except Exception as e:
        logger.error(f"Failed to send admin notification: {e}")
