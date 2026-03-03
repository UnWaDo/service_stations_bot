import logging
from aiogram import Router
from aiogram.filters import Command
from aiogram.types import Message
from service_stations_bot.database.repository import (
    CallRequestRepository,
    OrderStatusRequestRepository,
    BookingRequestRepository,
    ServiceStationRepository,
)

logger = logging.getLogger(__name__)
router = Router()


@router.message(Command("admin_stats"))
async def cmd_admin_stats(message: Message, session):
    call_requests_count = await CallRequestRepository.count(session)
    processed_calls_count = await CallRequestRepository.count_processed(session)

    order_inquiries_count = await OrderStatusRequestRepository.count(session)
    processed_orders_count = await OrderStatusRequestRepository.count_processed(session)

    bookings_count = await BookingRequestRepository.count(session)
    processed_bookings_count = await BookingRequestRepository.count_processed(session)

    stations_count = await ServiceStationRepository.count(session)

    stats_text = (
        "📊 <b>Статистика бота</b>\n\n"
        f"<b>Звонки:</b> {call_requests_count} всего, {processed_calls_count} обработано\n"
        f"<b>Запросы по заказам:</b> {order_inquiries_count} всего, {processed_orders_count} обработано\n"
        f"<b>Записи на ремонт:</b> {bookings_count} всего, {processed_bookings_count} обработано\n"
        f"<b>Станций:</b> {stations_count}\n\n"
        f"<b>Необработанных:</b>\n"
        f"• Звонков: {call_requests_count - processed_calls_count}\n"
        f"• Запросов по заказам: {order_inquiries_count - processed_orders_count}\n"
        f"• Записей на ремонт: {bookings_count - processed_bookings_count}"
    )

    await message.answer(stats_text, parse_mode="HTML")
