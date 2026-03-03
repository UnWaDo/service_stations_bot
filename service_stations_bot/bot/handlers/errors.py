import logging
from aiogram import Router, F
from aiogram.types import Message, CallbackQuery, ErrorEvent
from aiogram.filters.exception import ExceptionTypeFilter
from aiogram.exceptions import TelegramAPIError

logger = logging.getLogger(__name__)
router = Router()


@router.error(ExceptionTypeFilter(TelegramAPIError))
async def handle_api_error(event: ErrorEvent):
    logger.error(f"Telegram API Error: {event.exception}", exc_info=True)
    
    if event.update.callback_query:
        await event.update.callback_query.answer(
            "⚠️ Ошибка соединения с Telegram. Попробуйте позже.",
            show_alert=True
        )
    elif event.update.message:
        await event.update.message.answer(
            "⚠️ Ошибка соединения с Telegram. Попробуйте позже."
        )


@router.error()
async def handle_generic_error(event: ErrorEvent):
    logger.error(f"Unhandled error: {event.exception}", exc_info=True)
    
    if event.update.callback_query:
        await event.update.callback_query.answer(
            "❌ Произошла непредвиденная ошибка. Попробуйте позже.",
            show_alert=True
        )
    elif event.update.message:
        await event.update.message.answer(
            "❌ Произошла непредвиденная ошибка. Попробуйте позже."
        )
