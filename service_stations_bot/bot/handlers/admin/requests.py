import logging
from datetime import datetime
from aiogram import Router, F
from aiogram.fsm.context import FSMContext
from aiogram.types import (
    Message,
    CallbackQuery,
    InlineKeyboardMarkup,
    InlineKeyboardButton,
)
from aiogram.filters import Command

from service_stations_bot.config import settings
from service_stations_bot.database.repository import (
    CallRequestRepository,
    OrderStatusRequestRepository,
    BookingRequestRepository,
    ServiceStationRepository,
)
from service_stations_bot.utils.user import get_user_mention
from service_stations_bot.utils.telegram import safe_edit
from service_stations_bot.bot.keyboards.callback_data import AdminActionCallback

logger = logging.getLogger(__name__)
router = Router()


@router.message(Command("admin_requests"))
async def cmd_admin_requests(message: Message, session):
    pending_calls = await CallRequestRepository.get_pending(session, limit=5)
    pending_orders = await OrderStatusRequestRepository.get_pending(session, limit=5)
    pending_bookings = await BookingRequestRepository.get_pending(session, limit=5)

    if not pending_calls and not pending_orders and not pending_bookings:
        await message.answer("✅ Все заявки обработаны!")
        return

    requests_text = "📋 <b>Необработанные заявки</b>\n\n"

    if pending_calls:
        requests_text += "<b>Звонки:</b>\n"
        for i, call in enumerate(pending_calls, 1):
            requests_text += f"{i}. ID: {call.id} | 📱 {call.phone_number}"
            if call.name:
                requests_text += f" | 👤 {call.name}"
            requests_text += f" | {call.created_at.strftime('%d.%m %H:%M')}\n"
        requests_text += "\n"

    if pending_orders:
        requests_text += "<b>Запросы по заказам:</b>\n"
        for i, order in enumerate(pending_orders, 1):
            requests_text += f"{i}. ID: {order.id} | 🔢 {order.order_number} | {order.created_at.strftime('%d.%m %H:%M')}\n"
        requests_text += "\n"

    if pending_bookings:
        requests_text += "<b>Записи на ремонт:</b>\n"
        for i, booking in enumerate(pending_bookings, 1):
            requests_text += f"{i}. ID: {booking.id} | 🚗 {booking.car_brand} {booking.car_model} | {booking.created_at.strftime('%d.%m %H:%M')}\n"

    await message.answer(requests_text, parse_mode="HTML")


async def create_admin_notification_keyboard(
    request_type: str,
    request_id: int,
    status: str = "PD",
    locked_by_id: int | None = None,
) -> InlineKeyboardMarkup:
    keyboard = []

    if status == "PD":
        keyboard.append(
            [
                InlineKeyboardButton(
                    text="🔒 Взять в работу",
                    callback_data=AdminActionCallback(
                        action="lock", type=request_type, id=request_id
                    ).pack(),
                )
            ]
        )
    elif status == "LC":
        keyboard.append(
            [
                InlineKeyboardButton(
                    text="✅ Завершить",
                    callback_data=AdminActionCallback(
                        action="processed", type=request_type, id=request_id
                    ).pack(),
                ),
                InlineKeyboardButton(
                    text="🔓 Освободить",
                    callback_data=AdminActionCallback(
                        action="unlock", type=request_type, id=request_id
                    ).pack(),
                ),
            ]
        )

    return InlineKeyboardMarkup(inline_keyboard=keyboard)


@router.callback_query(AdminActionCallback.filter(F.action == "lock"))
async def handle_admin_lock(
    callback: CallbackQuery, callback_data: AdminActionCallback, session, db_user
):
    request_type = callback_data.type
    request_id = callback_data.id

    if request_type == "call":
        repository = CallRequestRepository
    elif request_type == "order":
        repository = OrderStatusRequestRepository
    elif request_type == "booking":
        repository = BookingRequestRepository
    else:
        await callback.answer("❌ Неизвестный тип заявки.")
        return

    request = await repository.get_by_id(session, request_id)
    if not request or request.status != "PD":
        await callback.answer("❌ Заявка уже взята в работу или обработана.")
        return

    await repository.update_status(
        session, request_id, status="LC", admin_id=db_user.id
    )

    await callback.answer(f"✅ Вы взяли заявку в работу.")

    admin_mention = get_user_mention(callback.from_user)
    
    # Use callback.message.html_text to preserve user mention links
    new_text = callback.message.html_text + f"\n\n<b>🔒 Взято в работу:</b> {admin_mention}"
    new_kb = await create_admin_notification_keyboard(
        request_type, request_id, status="LC", locked_by_id=db_user.id
    )

    await safe_edit(callback.message, new_text, parse_mode="HTML", reply_markup=new_kb)


@router.callback_query(AdminActionCallback.filter(F.action == "processed"))
async def handle_admin_processed(
    callback: CallbackQuery, callback_data: AdminActionCallback, session, db_user
):
    request_type = callback_data.type
    request_id = callback_data.id

    if request_type == "call":
        repository = CallRequestRepository
    elif request_type == "order":
        repository = OrderStatusRequestRepository
    elif request_type == "booking":
        repository = BookingRequestRepository
    else:
        await callback.answer("❌ Неизвестный тип заявки.")
        return

    request = await repository.get_by_id(session, request_id)
    if not request:
        await callback.answer("❌ Заявка не найдена.")
        return

    if request.status != "LC":
        await callback.answer("❌ Заявку сначала нужно взять в работу (Заблокировать).")
        return

    if request.locked_by_admin_id != db_user.id:
        await callback.answer("⛔ Эту заявку обрабатывает другой администратор.")
        return

    success = await repository.mark_as_processed(
        session, request_id, processed_by=db_user.id
    )

    if success:
        await callback.answer("✅ Заявка отмечена как обработанная.")

        admin_mention = get_user_mention(callback.from_user)
        
        # Use html_text to preserve links
        final_text = callback.message.html_text + f"\n✅ <b>Обработано:</b> {admin_mention}"
        await safe_edit(
            callback.message, final_text, parse_mode="HTML", reply_markup=None
        )

        log_text = (
            f"👨‍💼 <b>Администратор завершил обработку</b>\n\n"
            f"Тип: {request_type}\n"
            f"ID: {request_id}\n"
            f"Статус: OK\n"
            f"Администратор: {admin_mention}"
        )

        await callback.bot.send_message(
            chat_id=settings.bot.general_log_chat_id,
            text=log_text,
            parse_mode="HTML",
        )
    else:
        await callback.answer("❌ Ошибка при сохранении статуса.")


@router.callback_query(AdminActionCallback.filter(F.action == "unlock"))
async def handle_admin_unlock(
    callback: CallbackQuery, callback_data: AdminActionCallback, session, db_user
):
    request_type = callback_data.type
    request_id = callback_data.id

    if request_type == "call":
        repository = CallRequestRepository
    elif request_type == "order":
        repository = OrderStatusRequestRepository
    elif request_type == "booking":
        repository = BookingRequestRepository
    else:
        await callback.answer("❌ Неизвестный тип заявки.")
        return

    request = await repository.get_by_id(session, request_id)
    if not request or request.status != "LC":
        await callback.answer("❌ Заявка не заблокирована.")
        return

    if request.locked_by_admin_id != db_user.id:
        await callback.answer(
            "⛔ Эту заявку может освободить только тот, кто её заблокировал."
        )
        return

    await repository.update_status(session, request_id, status="PD", admin_id=None)

    await callback.answer("🔓 Заявка освобождена и снова доступна для всех.")

    # Use html_text to preserve links when reverting
    clean_text = callback.message.html_text.split("\n\n🔒 Взято в работу:")[0]
    new_kb = await create_admin_notification_keyboard(
        request_type, request_id, status="PD"
    )

    await safe_edit(
        callback.message, clean_text, parse_mode="HTML", reply_markup=new_kb
    )
