import logging
from aiogram import Bot
from aiogram.types import Message, InlineKeyboardMarkup
from aiogram.exceptions import TelegramBadRequest
from service_stations_bot.config import settings

logger = logging.getLogger(__name__)


async def safe_edit(message: Message, text: str, **kwargs) -> Message:
    try:
        return await message.edit_text(text, **kwargs)
    except TelegramBadRequest as e:
        if any(
            msg in e.message.lower()
            for msg in [
                "message can't be edited",
                "message to edit not found",
                "message is not modified",
            ]
        ):
            if "message is not modified" in e.message.lower():
                return message

            return await message.answer(text, **kwargs)

        logger.error(f"Failed to safe_edit: {e}")
        raise e


async def safe_delete(message: Message):
    try:
        await message.delete()
    except TelegramBadRequest as e:
        logger.warning(
            f"Could not delete message: {e.message}. Attempting to clear keyboard."
        )
        try:
            await message.edit_reply_markup(reply_markup=None)
        except TelegramBadRequest:
            pass


async def safe_edit_markup(message: Message, reply_markup=None):
    try:
        await message.edit_reply_markup(reply_markup=reply_markup)
    except TelegramBadRequest as e:
        if any(
            msg in e.message.lower()
            for msg in [
                "message can't be edited",
                "message to edit not found",
                "message is not modified",
            ]
        ):
            return
        logger.error(f"Failed to safe_edit_markup: {e}")
        raise e


async def send_admin_notifications(
    bot: Bot,
    text: str,
    reply_markup: InlineKeyboardMarkup | None = None,
    station_chat_id: str | int | None = None,
):
    try:
        await bot.send_message(
            chat_id=settings.bot.general_log_chat_id,
            text=text,
            parse_mode="HTML",
            reply_markup=reply_markup,
        )
    except Exception as e:
        logger.error(f"Failed to send to general chat: {e}")

    if station_chat_id and str(station_chat_id) != str(
        settings.bot.general_log_chat_id
    ):
        try:
            await bot.send_message(
                chat_id=station_chat_id,
                text=text,
                parse_mode="HTML",
                reply_markup=reply_markup,
            )
        except Exception as e:
            logger.error(f"Failed to send to station chat {station_chat_id}: {e}")
