import logging
from datetime import datetime

from aiogram import Bot, F, Router
from aiogram.filters import StateFilter
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message

from service_stations_bot.bot.handlers.admin import (
    create_admin_notification_keyboard,
)
from service_stations_bot.bot.keyboards.main_menu import (
    get_cancel_keyboard,
    get_main_menu_keyboard,
)
from service_stations_bot.bot.keyboards.stations import get_stations_keyboard
from service_stations_bot.bot.keyboards.callback_data import (
    StationCallback,
    PaginationCallback,
)
from service_stations_bot.bot.states.order_check import OrderCheckStates
from service_stations_bot.config import settings
from service_stations_bot.database.repository import (
    OrderStatusRequestRepository,
    ServiceStationRepository,
)
from service_stations_bot.utils.user import get_user_mention
from service_stations_bot.utils.telegram import safe_edit, send_admin_notifications
from service_stations_bot.bot.texts import Messages

logger = logging.getLogger(__name__)
router = Router()


@router.callback_query(PaginationCallback.filter(), StateFilter(OrderCheckStates))
@router.callback_query(PaginationCallback.filter(), StateFilter(None))
async def handle_order_stations_page(
    callback: CallbackQuery, callback_data: PaginationCallback
):
    await safe_edit(
        callback.message,
        Messages.SELECT_STATION,
        reply_markup=await get_stations_keyboard(callback_data.page),
    )
    await callback.answer()


@router.message(F.text == "📦 Проверить заказ")
async def start_order_check(message: Message, state: FSMContext):
    await state.set_state(OrderCheckStates.select_station)
    await message.answer(
        Messages.ORDER_START,
        parse_mode="HTML",
        reply_markup=await get_stations_keyboard(),
    )


@router.callback_query(StationCallback.filter(), StateFilter(OrderCheckStates))
@router.callback_query(StationCallback.filter(), StateFilter(None))
async def handle_order_station_selection(
    callback: CallbackQuery, callback_data: StationCallback, state: FSMContext, session
):
    station = await ServiceStationRepository.get_by_id(session, callback_data.id)

    if station:
        await state.update_data(station_id=callback_data.id, station_name=station.name)
        await state.set_state(OrderCheckStates.enter_order_number)

        await callback.message.delete()
        await callback.message.answer(
            Messages.ORDER_NUMBER_PROMPT.format(station_name=station.name),
            parse_mode="HTML",
            reply_markup=get_cancel_keyboard(),
        )
    else:
        await safe_edit(
            callback.message,
            Messages.STATION_NOT_FOUND,
            reply_markup=await get_stations_keyboard(),
        )

    await callback.answer()


@router.message(StateFilter(OrderCheckStates.enter_order_number))
async def process_order_number(message: Message, state: FSMContext, session, db_user):
    order_number = message.text.strip().upper()

    if not order_number:
        await message.answer(
            Messages.ERR_EMPTY,
            reply_markup=get_cancel_keyboard(),
        )
        return

    if len(order_number) > 20:
        await message.answer(
            Messages.ERR_TOO_LONG.format(max_len=20),
            reply_markup=get_cancel_keyboard(),
        )
        return

    data = await state.get_data()
    station_id = data.get("station_id")

    await state.update_data(order_number=order_number)
    await state.set_state(None)

    inquiry = await OrderStatusRequestRepository.create(
        session, user_id=db_user.id, order_number=order_number, station_id=station_id
    )

    inquiry_id = inquiry.id

    await message.answer(
        Messages.ORDER_SUCCESS.format(order_number=order_number),
        parse_mode="HTML",
        reply_markup=get_main_menu_keyboard(),
    )

    await notify_admin_about_order_inquiry(
        message.bot, order_number, message.from_user, inquiry_id, session
    )


async def notify_admin_about_order_inquiry(
    bot: Bot, order_number: str, user, inquiry_id: int, session
):
    try:
        inquiry = await OrderStatusRequestRepository.get_by_id(session, inquiry_id)

        notification_text = (
            f"📦 <b>Новый запрос по заказу</b>\n\n"
            f"🔢 <b>Номер заказа:</b> <code>{order_number}</code>\n"
        )

        if inquiry and inquiry.station:
            notification_text += f"📍 <b>Станция:</b> {inquiry.station.name}\n"

        notification_text += (
            f"👤 <b>Пользователь:</b> {get_user_mention(user)} (ID: {user.id})\n"
            f"🕐 <b>Время:</b> {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n\n"
            f"<i>Пользователь ожидает информацию по заказу.</i>"
        )

        keyboard = await create_admin_notification_keyboard(
            "order", inquiry_id, status="PD"
        )

        await send_admin_notifications(
            bot,
            notification_text,
            reply_markup=keyboard,
            station_chat_id=(
                inquiry.station.notification_chat_id
                if inquiry and inquiry.station
                else None
            ),
        )
    except Exception as e:
        logger.error(f"Failed to send admin notification: {e}")
